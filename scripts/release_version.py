# SPDX-License-Identifier: AGPL-3.0-only
"""版本号规则的可执行版本（用户 2026-10-02 澄清）。

**规则**：版本号**只跟"最新 Release"比** ——
本地保持在「最新 Release + 1」；GitHub 上**只推了源码（main 更新）但没发 Release 时，版本号不用改**。

为什么要有这个模块：这条规则以前只写在文档与注释里、靠人记 —— 2026-09-29 就因为
"每加一个改动就 +1"凭空吃掉了两个版本号（用户原话：「**你都没推github你为什么又变版本号**」）。
现在把判据做成一个函数，`build_release.py` 与 `prepare_release.py` 各调一次，
**改号前后都能当场看到结论**。

**联网失败绝不阻断**：查不到最新 Release 时返回 `ok=None`，调用方**只提示、不中止**
（这条规则本身是用户可随时豁免的软约束，不能因为网络卡住发版）。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_PY = ROOT / "endfieldmodcontroller" / "version.py"
REPO = "jing-hy/EndfieldModController"


def read_version() -> str:
    match = re.search(r'__version__\s*=\s*"([^"]+)"', VERSION_PY.read_text(encoding="utf-8"))
    if not match:
        raise SystemExit("!! version.py 里找不到 __version__")
    return match.group(1)


def _via_gh() -> str:
    """走本机已登录的 gh CLI（用户机器上它通常已认证，且能借到加速通道）。"""
    try:
        result = subprocess.run(
            ["gh", "release", "view", "--repo", REPO, "--json", "tagName"],
            capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if result.returncode != 0:
        return ""
    try:
        return str(json.loads(result.stdout).get("tagName") or "").lstrip("vV")
    except (json.JSONDecodeError, AttributeError):
        return ""


def _via_api() -> str:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/releases/latest",
        headers={"User-Agent": "EndfieldModController-release-check",
                 "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001  （网络/证书/限流都算"查不到"）
        return ""
    return str(data.get("tag_name") or "").lstrip("vV")


def latest_release_version() -> str:
    """GitHub 最新 Release 的版本号（去掉 `v` 前缀）；查不到返回空串。"""
    return _via_gh() or _via_api()


def _strip_prerelease(value: str) -> str:
    """剥掉 `-beta` 之类的预发布后缀（口径与 `endfieldmodcontroller.version` 一致）。"""
    text = str(value or "").strip().lstrip("vV")
    return re.split(r"[-+]", text)[0].strip() or "0"


def next_version(version: str) -> str:
    parts = str(version or "").split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return ""
    major, minor, patch = (int(p) for p in parts)
    return f"{major}.{minor}.{patch + 1}"


def _version_key(value: str) -> tuple[int, ...]:
    """`2.0.0` → (2, 0, 0)；取不出三段数字时返回空元组（调用方据此跳过比较）。"""
    parts = str(value or "").strip().split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return ()
    return tuple(int(part) for part in parts)


def beta_index(value: str) -> int:
    """`1.7.4-beta.3` → 3；没有序号（`1.7.4-beta`）返回 0。"""
    match = re.search(r"beta[._-]?(\d+)", str(value or ""), re.IGNORECASE)
    return int(match.group(1)) if match else 0


def test_version(latest: str, current: str) -> str:
    """测试构建要写的版本号：`<最新 Release + 1>-beta.<序号>`。

    2026-12-05 用户：「test 用比最新多一，然后 beta.几，具体 beta 几由构建脚本自动计数」。
    序号基准就是 `current` 里已经有的 beta 序号 —— 同一 base 就 +1，换 base（发了新 Release）
    就从 1 重新开始。`latest` 传空（离线 / 本地没 tag）时：当前是 beta 就沿用它的 base 继续计数，
    当前是正式号就按「当前号 + 1」起步 —— 离线构建也要能出测试版，且计数不停。
    """
    current_base = _strip_prerelease(current)
    base = next_version(latest) if latest else ""
    if not base:
        base = current_base if beta_index(current) else next_version(current_base)
    else:
        # ★ 本地 base **已经领先最新 Release 超过一个号**（2026-12-06：线上 latest 是 1.7.5，
        #   而 v2 重构要给 2.0.0 的测试包）⇒ 这是有意的大版本跃迁，不能被 latest+1 拉回去。
        #   反例（修之前）：本地 2.0.0-beta.1 跑测试构建 —— latest=1.7.5 ⇒ base=1.7.6 ⇒
        #   版本被"降级"成 1.7.6-beta.1，用户要的 2.0.0 直接丢了。
        local_key = _version_key(current_base)
        latest_key = _version_key(base)
        if local_key and latest_key and local_key > latest_key:
            base = current_base
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(base or "")):
        return ""
    index = 1
    if current_base == base:
        index = beta_index(current) + 1
    return f"{base}-beta.{index}"


def release_ready_version(version: str) -> str:
    """发版构建（`build_release.py --release`）要求的版本号：必须**不带**预发布后缀。

    带 beta 的发版 exe 会让用户自更新无限提示（v1.0.19 的事故），所以这里直接把
    不合规的值挡回去（返回空串，调用方报错退出）。
    """
    text = str(version or "").strip()
    if not text or re.search(r"[-+]", text):
        return ""
    return text


def _commits_since(tag: str) -> int:
    """`<tag>..HEAD` 之间有多少个提交（查不到 tag / 不在 git 仓库里 → 0）。

    用来把"本地 == 最新 Release"分成两种情况：**刚发完版**（没有新提交，正常）与
    **发完版又攒了改动却没升号**（用户明确要求"有改动就领先一个版本"）。查不到就当作
    0（保守：不因为 git 环境问题让构建/推送被拦住）。
    """
    try:
        out = subprocess.run(
            ["git", "rev-list", "--count", f"{tag}..HEAD"],
            cwd=str(Path(__file__).resolve().parents[1]),
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10,
        )
    except Exception:  # noqa: BLE001
        return 0
    if out.returncode != 0:
        return 0
    try:
        return int((out.stdout or "0").strip() or "0")
    except ValueError:
        return 0


def check(local: str | None = None) -> dict[str, object]:
    """核对"本地版本号 vs 最新 Release"。返回 dict（含 `ok` / `kind` / `message`）。"""
    local = str(local or read_version())
    latest = latest_release_version()
    # ⚠️ 未发版时本地版本带 `-beta`（用户 2026-10-04 约定：本地 = Release+1 且加 -beta）
    #    ⇒ 比对前先剥掉后缀，否则「本地 1.0.10-beta vs Release 1.0.9」会被误判成"不是 +1"。
    local_base = _strip_prerelease(local)
    if not latest:
        return {
            "ok": None, "kind": "unknown", "local": local, "latest": "",
            "message": "查不到 GitHub 最新 Release（网络不通或 gh 未登录）—— 规则不变："
                       "本地应保持在「最新 Release + 1」（未发版时写成 `<那个号>-beta.N`，序号由构建脚本计数）；"
                       "只推了源码没发 Release 时不动号",
        }
    if local_base == latest:
        # ⚠️ `local == latest` **不一定是 OK**（2026-10-04 修）：用户规则是"本地/源码只要有
        # 改动就领先 Release 一个号"（原话：「不发 release，但是本地和源码如果有改动要领先
        # release 一个版本」）。原来这里一律 `ok=True`，于是"发完 Release 忘了 +1、又攒了一批
        # 改动"会**静默通过**检查。
        # 判据用 git 说实话：`<tag>..HEAD` 里有提交 ⇒ 有改动却没升号 ⇒ 不通过。
        ahead_commits = _commits_since(f"v{latest}")
        if ahead_commits:
            return {
                "ok": False, "kind": "same-with-commits", "local": local, "latest": latest,
                "message": f"本地 {local} 与最新 Release v{latest} 相同，但**`v{latest}` 之后还有 "
                           f"{ahead_commits} 个提交** —— 按规则应当升到 **{next_version(latest)}**"
                           f"（只有「准备重发同一个版本」才该保持相同）",
            }
        return {
            "ok": True, "kind": "same", "local": local, "latest": latest,
            "message": f"本地 {local} 与最新 Release v{latest} **相同**，且 `v{latest}` 之后没有新提交"
                       f" —— 属于「刚发完版、还没攒新改动」的正常状态",
        }
    if local_base == next_version(latest):
        return {
            "ok": True, "kind": "ahead-one", "local": local, "latest": latest,
            "message": f"本地 {local} = 最新 Release v{latest} + 1　✅ 符合规则"
                       f"（未发版时应写作 {next_version(latest)}-beta.N；"
                       f"main 上就算又推了源码没发 Release，这个号也不用动）",
        }
    # ★ 大版本跃迁（2026-12-06）：本地 base **已经高于「最新 Release + 1」**（线上 1.7.5、
    #   本地 2.0.0-beta.N）—— 这是有意的跃迁，不是"凭空吃掉版本号"。口径与 test_version 一致：
    #   构建算号时已经允许保留本地 base，这里若还按 +1 判会每推一次都报一句误导性 WARN。
    local_key = _version_key(local_base)
    one_key = _version_key(next_version(latest))
    # 只放行**主版本号更高**（1.x → 2.x）；同一个主版本里跳号（1.7.5 → 1.9.0）仍报错，
    # 那更像"凭空吃号"而不是有意跃迁。
    if local_key and one_key and local_key[0] > one_key[0]:
        return {
            "ok": True, "kind": "ahead-major", "local": local, "latest": latest,
            "message": f"本地 {local} 高于「最新 Release v{latest} + 1」（{next_version(latest)}）"
                       f" —— 视为有意的大版本跃迁，✅ 通过（发版时按正式号 tag）",
        }
    return {
        "ok": False, "kind": "off", "local": local, "latest": latest,
        "message": f"本地 {local} 不是「最新 Release v{latest} + 1」"
                   f"（应为 {next_version(latest)}，未发版时写成 {next_version(latest)}-beta.N）"
                   f" —— 检查是不是凭空吃掉了版本号，或者忘了先发 Release",
    }


def _fix_console() -> None:
    """Windows 控制台默认 GBK，结论里有 ✅ / ⚠ 这类字符会直接崩（单独跑这个脚本时必踩）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass


def report(prefix: str = "[版本号]") -> dict[str, object]:
    """核对并打印一行结论（给 build_release / prepare_release 直接调）。"""
    _fix_console()
    result = check()
    if result["ok"] is None:
        print(f"{prefix} {result['message']}", flush=True)
    else:
        head = "OK  " if result["ok"] else "WARN"
        print(f"{prefix} {head} {result['message']}", flush=True)
    return result


if __name__ == "__main__":
    result = report()
    raise SystemExit(0 if result["ok"] is not False else 1)