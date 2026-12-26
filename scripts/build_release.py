# SPDX-License-Identifier: AGPL-3.0-only
"""构建流程的唯一入口：静态检查 → 构建最新版 → 带版本号副本 → 伪旧版 → 归置旧版 → 同步测试目录。

用法：
    python scripts/build_release.py                  # 测试构建（推荐）：自动把版本号推进到 <最新 Release+1>-beta.<N>
    python scripts/build_release.py --release         # 发版构建：版本号必须是正式号（不带 beta），否则中止
    python scripts/build_release.py --with-tests     # 构建前跑**全量**测试（内部走 run_tests.py）
    python scripts/build_release.py --skip-tests     # 构建前不跑测试（默认跑与改动相关的，见下）
    python scripts/build_release.py --skip-checks    # 跳过静态检查（只在明确知道原因时用）
    python scripts/build_release.py --skip-addon     # 不重编 ReShade 面板（沿用上次产物）
    python scripts/build_release.py --skip-modtest   # 不同步进测试目录
python scripts/build_release.py --no-push        # 不自动推 main（默认构建完就推）
    python scripts/build_release.py --with-fake-old      # 额外构建伪旧版（测自更新用，约 +19s）
python scripts/build_release.py --modtest-fake-old # 测试目录改放伪旧版（隐含 --with-fake-old）
python scripts/build_release.py --modtest-both     # 最新版与伪旧版**都**放进测试目录

两个版本形态（词与 `endfieldmodcontroller/edition.py` 一致；**默认两版都做**，
2026-12-05 用户：「你 beta 版本打包为什么不打 lite」—— 以前缺省只做完整版，于是 beta
包里的 Lite 一直是上一版的旧产物，而用户装的正是 Lite ⇒ 等于没更新）：

    python scripts/build_release.py --edition full     # 只做完整版（快速验证用）
    python scripts/build_release.py --edition lite     # 只做轻量版（不打包任何 ReShade 二进制）
    python scripts/build_release.py --all-editions     # 显式两版（与缺省等价）

产出（全部在 `dist\\`）：

    EndfieldModController.exe                      完整版最新（默认，行为与以前一样）
    EndfieldModController-<版本>.exe               完整版带版本号副本（本地留档，不上传）
    EndfieldModController-0.1.9-from-<版本>.exe    完整版伪旧版（版本号 0.1.9、代码最新，测自更新）
    EndfieldModController-Lite.exe                 轻量版最新（`--edition lite` / `--all-editions`）
    EndfieldModController-Lite-<版本>.exe          轻量版带版本号副本（本地留档，不上传）
    EndfieldModController-Lite-0.1.9-from-<版本>.exe  轻量版伪旧版（同上，按需构建）
    _old\\                                         上一代及更早的带版本号副本（自动归置）

构建记录（`prepare_release.py` 的发版闸读它）：`dist/build-info.json` 记**完整版**、
`dist/build-info-lite.json` 记**轻量版** —— 两版各写各的文件，`--all-editions` 时不会互相
覆盖；两次构建写的是两个文件，谁都不会把对方那条记录写坏。

最后一步会把 exe 同步进**测试目录** `..\\modtest\\`：先清掉**本次要放的形态**原有的 `*.exe`，
再放最新版（带 `--modtest-fake-old` 则改放伪旧版，用来测自更新）。默认放**一份**；
`--all-editions` 时两版**各放一份**（`EndfieldModController.exe` / `EndfieldModController-Lite.exe`）。
只构建一版时**不会删掉另一版**（两版可以并排留在 modtest 里）。
**只有 EMC 自己**在运行才跳过同步、且不杀进程（2026-11-28 用户要求：不再检查游戏本体 / XXMI）；
除 exe 外什么都不动（`config.json` / `runtime\\` / `library\\` / `assets\\`）。
`--skip-modtest` 可整步关掉。

静态检查（任一失败即中止，**不会**产出半成品）：

    1) 所有 Python 模块 py_compile
    2) 前端产物新鲜度校验（web/dist/index.html 不得比 frontend/src 旧）

⚠️ **单元测试的实现在 `scripts/run_tests.py`**（2026-10-09 用户要求：「本机不做**并行**构建
和测试，你要拆两个脚本出来」）；本文件只调它，不另起一套 pytest 参数。

默认跑**与改动相关**的测试（`run_tests.py --changed`：改动的测试文件 + 组映射 + 内容引用，
外加守护组；**改了源码却一条测试都挑不出来 ⇒ 直接中止**，不许带着假绿构建）。
要跑全量加 `--with-tests`；确定不必测（只改文档 / 只是重新打包）加 `--skip-tests`。
该脚本**一律串行**（2026-10-12 用户拍板）。

发布（上传）不在本脚本里 —— 见 `scripts/prepare_release.py`。
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import py_compile
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_version import (  # noqa: E402
    release_ready_version,
    report as report_version_rule,
    test_version as compute_test_version,
)

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OLD_DIR = DIST / "_old"
VERSION_PY = ROOT / "endfieldmodcontroller" / "version.py"
APP_NAME = "EndfieldModController"
APP_NAME_LITE = "EndfieldModController-Lite"
#: 版本形态 → exe 名（与 `build_exe.py` 的 `APP_NAMES` 同一套；脚本之间**刻意不互相 import**，
#: 见 `build_deps_bundle.py` 里 `_resolve_modtest_dir` 那句注释的做法）。
EDITIONS: tuple[str, ...] = ("full", "lite")
APP_NAMES: dict[str, str] = {"full": APP_NAME, "lite": APP_NAME_LITE}
FAKE_VERSION = "0.1.9"
# 测试目录：默认是工作区**旁边**的 modtest（`D:\zmdmod\modecontroller` → `D:\zmdmod\modtest`）。
# 构建完自动把最新版 exe 同步进去（用户 2026-09-30：「这个需要构建脚本自动处理」——
# 以前每次都要他提醒我复制）。
#
# ⚠️ 2026-10-09 加 `<工作区名>-modtest` 这条判据：用户把工作区放在 `D:\emc`，而他的测试
#    目录叫 `D:\emc-modtest`（不是 `D:\modtest`）。用户原话：「以后 D:\emc-modtest 等效于
#    那边的 modtest，我都会在这里测试，你构建完也复制一份进来」。
#    工作区名不带 `-modtest` 后缀且那个目录不存在时，退回原来的 `<父目录>\modtest`，
#    老布局（`D:\zmdmod`）不受影响。
def _resolve_modtest_dir() -> Path:
    sibling = ROOT.parent / f"{ROOT.name}-modtest"
    if sibling.is_dir():
        return sibling
    return ROOT.parent / "modtest"


MODTEST_DIR = _resolve_modtest_dir()
# 只有 **EMC 自己**在跑时才挡住替换（不杀进程、等他自己退出）。
# ⚠️ 2026-11-28 用户要求：**不要再检查游戏本体 / XXMI Launcher** —— 它们开着并不妨碍
#   把 exe 复制进测试目录（复制不碰它们正在用的文件），以前把它们算进去，结果
#   「游戏开着 ⇒ 整个跳过同步」，两版测试包放不进去。
# 前缀匹配：完整版是 EndfieldModController，轻量版是 EndfieldModController-Lite，都算。
GUARD_PROCESS_PREFIX = "EndfieldModController"


def _fix_console() -> None:
    """中文 Windows 控制台默认 GBK，直接 print 项目里的中文/特殊字符会崩。"""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except Exception:  # noqa: BLE001
        pass


_SHA256_CACHE: dict[tuple[str, int, int], str] = {}


def sha256_of(path: Path) -> str:
    """按 (路径, 字节数, mtime_ns) 缓存 SHA256，避免同一轮构建对 50MB exe 重复哈希。"""
    try:
        st = path.stat()
        key = (str(path.resolve()), st.st_size, st.st_mtime_ns)
    except OSError:
        key = None
    if key is not None and key in _SHA256_CACHE:
        return _SHA256_CACHE[key]
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    result = digest.hexdigest()
    if key is not None:
        _SHA256_CACHE[key] = result
    return result


def read_version() -> str:
    match = re.search(r'__version__ = "([^"]+)"', VERSION_PY.read_text(encoding="utf-8"))
    if not match:
        raise SystemExit("!! version.py 里找不到 __version__")
    return match.group(1)


def write_version(new_version: str) -> None:
    """把 version.py 里的 `__version__` 改成 new_version（只动那一行，写完回读）。"""
    text = VERSION_PY.read_text(encoding="utf-8")
    updated, count = re.subn(r'__version__ = "[^"]+"', f'__version__ = "{new_version}"', text, count=1)
    if count != 1:
        raise SystemExit("!! version.py 里找不到 __version__，无法写入测试版本号")
    VERSION_PY.write_text(updated, encoding="utf-8", newline="\n")
    back = read_version()
    if back != new_version:
        raise SystemExit(f"!! 版本号写回异常：期望 {new_version}，实际 {back}")


def apply_test_version(version: str) -> str:
    """测试构建：把版本号推进到 `<最新 Release + 1>-beta.<序号>`（序号自动计数）。

    2026-12-05 用户：「test 用比最新多一，然后 beta.几，具体 beta 几由构建脚本自动计数」。
    计数基准是 version.py 里已有的 beta 序号（同一 base 就 +1），所以源码、产物、
    远端 main 三者看到的是同一个测试版本号；发版构建走 `--release`，不经过这里。
    """
    latest = latest_release_version()
    target = compute_test_version(latest, version)
    if not target:
        print(f"[版本号] 推不出测试版本号（latest={latest!r}，本地={version}）—— 沿用 {version}",
              flush=True)
        return version
    if target == version:
        print(f"[版本号] 测试构建沿用 {version}", flush=True)
        return version
    write_version(target)
    print(f"[版本号] 测试构建：{version} → {target}（最新 Release v{latest or '?'} + 1，beta 序号自动计数）",
          flush=True)
    return target


def require_release_version(version: str) -> str:
    """`--release`（发版构建）：版本号必须是正式号，否则中止 —— 带 beta 的发版 exe 会让
    用户自更新无限提示（v1.0.19 的事故）。"""
    ready = release_ready_version(version)
    if not ready:
        raise SystemExit(
            f"!! --release 要求正式版本号，但当前是 {version!r}。"
            "\n   发版顺序：① 先把 version.py / README 收成正式号（去掉 -beta.N）；"
            "② 再跑 python scripts/build_release.py --release。"
            "\n   日常测试构建**不要**加 --release —— 脚本会自动给 <最新 Release+1>-beta.<N>。"
        )
    return ready


def parse_editions(args: list[str]) -> list[str]:
    """本次要构建哪些形态：**缺省两版都做**；`--edition X` 只做那一版。

    2026-12-05 用户（原话）：「你 beta 版本打包为什么不打 lite，上次没打，你看看 release
    里的 lite 是不是真的」—— 查证结果：`v1.7.4-beta.3` 那个 Release 挂的
    `EndfieldModController-Lite.exe` 是 **v1.7.3** 的旧文件（`build-info-lite.json` 写着
    1.7.3、sha256 与 beta.2 那次一致）。原因是缺省只构建完整版，Lite 沿用 dist 里上次的
    产物，而上传只看"文件在不在"。⇒ 缺省改成两版，别再靠记性。

    取值口径与 `build_exe.py` 的 `--edition` 一致（同一份 `EDITIONS`）。两个脚本**刻意不
    互相 import**：import 会把对方的模块级代码（控制台 reconfigure、路径探测）一并拉进来，
    所以这十几行各留一份 —— 同样的先例在 `build_deps_bundle._resolve_modtest_dir`。
    """
    if "--all-editions" in args:
        return list(EDITIONS)
    edition = ""
    for index, item in enumerate(args):
        if item == "--edition" and index + 1 < len(args):
            edition = args[index + 1]
        elif item.startswith("--edition="):
            edition = item.split("=", 1)[1]
    if not str(edition).strip():
        return list(EDITIONS)          # 不指定 = 两版都构建（见上面那条）
    value = str(edition).strip().lower()
    if value not in EDITIONS:
        raise SystemExit(f"!! --edition 只能是 {'/'.join(EDITIONS)}，收到的是 {edition!r}")
    return [value]


def edition_label(edition: str) -> str:
    return "轻量版" if edition == "lite" else "完整版"


def exe_name(edition: str) -> str:
    """某个形态「最新版」的 exe 名（不带目录）。"""
    return f"{APP_NAMES[edition]}.exe"


def versioned_name(edition: str, version: str) -> str:
    """某个形态「带版本号副本」的 exe 名。"""
    return f"{APP_NAMES[edition]}-{version}.exe"


def fake_old_name(edition: str, version: str) -> str:
    """某个形态「伪旧版」的 exe 名。"""
    return f"{APP_NAMES[edition]}-{FAKE_VERSION}-from-{version}.exe"


def build_info_path(edition: str) -> Path:
    """某个形态的构建记录文件路径。

    完整版沿用历史名 `dist/build-info.json`（`prepare_release.py` 的发版闸读它）；
    轻量版写 `dist/build-info-lite.json`。**两版各写各的文件**，因此 `--all-editions`
    或者"先建完整版、再单独建轻量版"都不会把对方那条记录覆盖掉。

    ⚠️ 轻量版构建**不动** `build-info.json`（否则发版闸会拿 Lite 的内嵌版本去核对完整版的
    exe）；反过来完整版也不碰 `build-info-lite.json`。
    """
    return DIST / ("build-info.json" if edition == "full" else f"build-info-{edition}.json")


def record_build_info(edition: str, version: str) -> None:
    """把某个形态"exe 内嵌的版本"写进它的构建记录（见 `build_info_path`）。

    `prepare_release.py` 的发版闸读这个文件：exe 必须**自称**本次要发布的正式号，否则用户
    装上后会自更新无限提示（v1.0.19 的事故）。`edition` 字段让发版闸分得清两版 ——
    「完整版的记录」和「轻量版的记录」绝不会落进同一个文件。
    """
    import json as _json

    exe = DIST / exe_name(edition)
    path = build_info_path(edition)
    try:
        path.write_text(_json.dumps({
            "version": version,
            "edition": edition,
            "artifact": exe.name,
            "sha256": sha256_of(exe),
            "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        print(f"      !! {path.name} 写入失败：{exc}", flush=True)
        return
    # 只影响显示的路径写法（测试里 `DIST` 会被指到临时目录），失败不该让上面那次"写成功"
    # 被当成"写失败"报出来。
    try:
        shown: Path | str = path.relative_to(ROOT)
    except ValueError:
        shown = path
    print(f"      已记录 {shown}（{edition_label(edition)}内嵌版本 = {version}）", flush=True)


# 发版时**必须和 version.py 一起改**的地方（用户 2026-09-30 要求：
# 「现在github的readme没更新，**以后每次推 release 的时候都要更新**」）。
def _plain_version(value: str) -> str:
    """去掉前缀 v 与 `-beta` 之类的后缀，只留数字号。"""
    return re.split(r"[-+]", str(value or "").strip().lstrip("vV"))[0].strip()


def _version_key(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", _plain_version(value))) or (0,)


def latest_release_version() -> str:
    """本地 git tag 里最新的**正式**版本号（不带 v、不带 -beta）；取不到返回空串。

    只读本地 tag、**不联网** —— 构建不该因为查不到 GitHub 就失败（离线构建也要能跑）。
    """
    try:
        result = subprocess.run(["git", "tag", "-l", "v*"], cwd=str(ROOT),
                                capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
    except OSError:
        return ""
    best = ""
    for line in (result.stdout or "").splitlines():
        tag = line.strip()
        if not tag or re.search(r"[-+]", tag):
            continue                      # 预发布 tag 不算"最新 Release"
        if not best or _version_key(tag) > _version_key(best):
            best = _plain_version(tag)
    return best


def _check_structure_raw(args: list[str]) -> tuple[bool, list[str]]:
    if "--skip-structure-check" in args:
        if "--release" in args:
            return False, ["!! 发版构建（--release）禁止使用 --skip-structure-check 跳过结构树校验。"]
        return True, ["[结构树] 已按参数跳过（--skip-structure-check）"]
    cmd = [sys.executable, "scripts/check_structure.py"]
    if "--release" in args:
        cmd.append("--check-stale")
    completed = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
    lines = (completed.stdout or "").strip().splitlines()
    if completed.stderr and completed.stderr.strip():
        lines.extend(completed.stderr.strip().splitlines())
    return completed.returncode == 0, lines


def check_structure(args: list[str]) -> bool:
    """结构树门禁：release / 构建前必须确认 `docs/structure/` 已更新，没更新直接拒。"""
    ok, lines = _check_structure_raw(args)
    for line in lines:
        print(line, flush=True)
    return ok


def _check_docs_raw() -> tuple[bool, list[str]]:
    try:
        result = subprocess.run(
            [sys.executable, "scripts/check_docs.py"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120,
        )
    except Exception as exc:  # noqa: BLE001
        return False, [f"[文档] 检查没跑起来：{exc} —— 本轮构建已中止。"]
    lines = ["  " + line for line in (result.stdout or "").strip().splitlines()]
    if result.returncode != 0:
        lines.append("[文档] ⚠ 上面列出的地方要改；**本轮构建已中止**。")
        return False, lines
    return True, lines


def check_docs() -> bool:
    """对外文档与 skill 的合规检查（版本行中英四份 + 发布说明标题 + skill 违禁词）。"""
    print("[文档] 核对版本行与 skill 规范…", flush=True)
    ok, lines = _check_docs_raw()
    for line in lines:
        print(line, flush=True)
    return ok

def run(cmd: list[str], *, label: str) -> None:
    print(f"[build] {label} …", flush=True)
    started = time.time()
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode != 0:
        raise SystemExit(f"!! {label} 失败（exit {result.returncode}），已中止，未产出任何产物")
    print(f"[build] {label} 完成（{time.time() - started:.1f}s）", flush=True)


def static_checks(*, tests_mode: str = "changed") -> None:
    print("[1/7] 静态检查", flush=True)
    # ① Python 语法/编译（进程内执行，省去起子进程开销）
    modules = sorted((ROOT / "endfieldmodcontroller").glob("*.py"))
    for mod in modules:
        try:
            py_compile.compile(str(mod), doraise=True)
        except py_compile.PyCompileError as exc:
            raise SystemExit(f"!! py_compile 失败：\n{exc}") from exc
    print(f"      py_compile ok（{len(modules)} 个模块）", flush=True)

    # ② 前端产物校验：若缺失或比 frontend/ 输入旧，自动调用一次 build_frontend.py 重建
    #    （后续所有 build_exe.py 统一传 --skip-frontend，避免 full/lite 重复跑 Vite）。
    dist_html = ROOT / "web" / "dist" / "index.html"
    overlay_html = ROOT / "web" / "dist" / "overlay" / "overlay.html"
    frontend_dir = ROOT / "frontend"
    need_rebuild = not (dist_html.is_file() and overlay_html.is_file())
    if not need_rebuild and frontend_dir.is_dir():
        oldest_out = min(dist_html.stat().st_mtime, overlay_html.stat().st_mtime)
        skip_dirs = {"node_modules", "dist", ".vite"}
        for path in frontend_dir.iterdir():
            if path.is_file():
                if path.name != "demo-state.json" and path.stat().st_mtime > oldest_out:
                    need_rebuild = True
                    break
                continue
            if not path.is_dir() or path.name in skip_dirs:
                continue
            if any(
                p.is_file() and p.name != "demo-state.json"
                and not skip_dirs.intersection(p.parts)
                and p.stat().st_mtime > oldest_out
                for p in path.rglob("*")
            ):
                need_rebuild = True
                break
    if need_rebuild:
        print("      前端产物缺失或过期 → 自动重建一次（scripts/build_frontend.py）…", flush=True)
        run([sys.executable, "scripts/build_frontend.py"], label="构建前端产物")
    if not dist_html.is_file() or not overlay_html.is_file():
        raise SystemExit("!! 缺少前端产物（web/dist/index.html 或 overlay.html）")
    print(f"      前端产物 ok（web/dist/index.html {dist_html.stat().st_size:,} B）", flush=True)
    try:
        tracked = subprocess.run(
            ["git", "ls-files", "--error-unmatch", str(dist_html.relative_to(ROOT))],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if tracked.returncode != 0:
            print("      !! web/dist/index.html 还没提交进 git —— 记得 `git add web/dist/index.html`",
                  flush=True)
    except Exception:  # noqa: BLE001
        pass

    # ③ 单元测试：**已经拆出去**（见 `scripts/run_tests.py`；本文件不再自带 pytest 参数）。
    if tests_mode == "skip":
        print("      单元测试：已按 --skip-tests 跳过", flush=True)
    elif tests_mode == "full":
        run_tests_script("")
    else:
        run_tests_script("--changed")


def run_tests_script(arg: str) -> None:
    """跑 `scripts/run_tests.py`（偶发失败自动重试）；`arg` 为空 ⇒ 全量，`--changed` ⇒ 只跑相关的。

    测试实现只有一份，就在那个脚本里（重试、失败行摘录、串行约定都在那边）；本脚本不带
    pytest 参数。失败即中止：不许产出半成品。
    """
    script = ROOT / "scripts" / "run_tests.py"
    if not script.is_file():
        raise SystemExit(f"!! 找不到 {script} —— 测试入口已拆出去，缺了它别带 --with-tests 构建")
    what = "全量" if not arg else "与改动相关的"
    print(f"      调 scripts/run_tests.py（{what}）…", flush=True)
    result = subprocess.run([sys.executable, str(script), *([arg] if arg else [])], cwd=str(ROOT))
    if result.returncode != 0:
        raise SystemExit("!! 测试未通过，已中止，未产出任何产物")


def archive_old_exes(version: str) -> list[str]:
    """把 dist 里**非当前版本**的带版本号副本挪到 `_old\\`；旧伪旧版直接删。

    用户 2026-10-01 的规则：历史版本在下一版构建后归到单独目录；伪旧版"上一代用完就删"。
    ⚠️ `keep` 一律按**全部形态**算（`for edition in EDITIONS`），不是只按本次构建的那几个：
    `--edition lite` 单建轻量版时，完整版的 `EndfieldModController.exe` /
    `…-<版本>.exe` 也是当前产物，绝不能因为"这次没建它"就被归进 `_old`。
    """
    moved: list[str] = []
    OLD_DIR.mkdir(parents=True, exist_ok=True)
    keep: set[str] = set()
    for edition in EDITIONS:
        keep |= {exe_name(edition), versioned_name(edition, version),
                 fake_old_name(edition, version)}
    for item in sorted(DIST.glob(f"{APP_NAME}*.exe")):
        if item.name in keep:
            continue
        if f"-{FAKE_VERSION}-from-" in item.name:
            item.unlink()
            print(f"      删除上一代伪旧版：{item.name}", flush=True)
            continue
        target = OLD_DIR / item.name
        if target.exists():
            target.unlink()
        shutil.move(str(item), str(target))
        moved.append(item.name)
        print(f"      归置旧版本：{item.name} → _old\\", flush=True)
    return moved


def clean_dist_extras() -> None:
    """让 `dist\\` 只留构建产物：清掉"跑过 exe 留下的运行数据"和 onedir 残留。

    用户 2026-10-01 要求「只留构建产物」。这些都属于可再生成的运行数据：
    `config.json` / `runtime\\` / `library\\` 是 exe 在 dist 里启动时自己建的，
    `EndfieldModController\\`（以及 `EndfieldModController-Lite\\`）是 `--onedir` 构建的
    残留目录（与 exe 同名）。
    """
    removed: list[str] = []
    for edition in EDITIONS:
        onedir = DIST / APP_NAMES[edition]
        if not onedir.is_dir():
            continue
        shutil.rmtree(onedir, ignore_errors=True)
        removed.append(f"{APP_NAMES[edition]}\\（onedir 残留）")
    for name in ("config.json", "library", "runtime"):
        target = DIST / name
        if target.is_dir():
            shutil.rmtree(target, ignore_errors=True)
            removed.append(f"{name}\\")
        elif target.is_file():
            target.unlink()
            removed.append(name)
    for item in removed:
        print(f"      清理非构建产物：{item}", flush=True)
    if not removed:
        print("      dist 里没有多余东西", flush=True)


def build_fake_old(version: str, edition: str) -> None:
    """临时把版本号改成 0.1.9 构建一次，产出该形态的伪旧版（版本号旧、代码最新）。

    伪旧版与正式版跑的是**同一套 PyInstaller**，只是 `version.py` 里的号临时改成 0.1.9，
    所以这里必须把 `--edition` 透传下去 —— 否则"轻量版伪旧版"会变成一份完整版 exe
    顶着 Lite 的名字，拿它测自更新根本测不到 Lite 的真实行为。
    """
    original = VERSION_PY.read_text(encoding="utf-8")
    VERSION_PY.write_text(original.replace(f'__version__ = "{version}"', f'__version__ = "{FAKE_VERSION}"'),
                          encoding="utf-8", newline="\n")
    try:
        run([sys.executable, "scripts/build_exe.py", "--skip-addon", "--skip-frontend", "--edition", edition],
            label=f"构建{edition_label(edition)}伪旧版（{FAKE_VERSION}）")
    finally:
        VERSION_PY.write_text(original, encoding="utf-8", newline="\n")
        restored = read_version()
        print(f"      version.py 已还原为 {restored}", flush=True)
        if restored != version:
            raise SystemExit(f"!! version.py 还原异常：期望 {version}，实际 {restored}")

    built = DIST / exe_name(edition)
    name = fake_old_name(edition, version)
    target = DIST / name
    shutil.move(str(built), str(target))
    shutil.copy2(target, ROOT / name)
    print(f"      伪旧版：dist\\{name} + 根目录同名副本", flush=True)


def _running_processes() -> list[str]:
    """返回正在运行的 **EMC** 进程名（改用 tasklist 毫秒级探测，避免起 PowerShell）。"""
    try:
        result = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return []
    found: set[str] = set()
    prefix = GUARD_PROCESS_PREFIX.lower()
    for row in csv.reader(io.StringIO(result.stdout or "")):
        if not row:
            continue
        name = row[0].strip()
        stem = name[:-4] if name.lower().endswith(".exe") else name
        if stem.lower().startswith(prefix):
            found.add(stem)
    return sorted(found)


def _modtest_edition(name: str) -> str:
    """测试目录里的一个 exe 属于哪个形态（按产物名判断：轻量版带 -Lite）。"""
    return "lite" if "-lite" in str(name).lower() else "full"


def sync_to_modtest(sources: list[Path], *, artifact: str = "latest") -> None:
    """把 exe 同步进测试目录（`<工作区父目录>\\modtest`）。

    用户 2026-09-30 的两条要求：
    ① 「**这个需要构建脚本自动处理**」—— 以前每次构建完都要他提醒我复制；
    ② 「以后都要把 modtest 里的**原来的 exe 去掉**，如果我没说就直接放**最新版**，
        你这次帮我把**伪旧版**放进去」→ 所以这里先清掉**本次形态**的旧 exe，
        再放指定的那几份：`artifact="latest"` → 最新版；`artifact="fake-old"` → 伪旧版；
        `artifact="both"` → 两者各一份。

    放几个由 `sources` 决定（`--all-editions` 时是"完整版 + 轻量版"两个文件），**目标文件名
    一律沿用源文件名** —— 完整版因此仍是 `EndfieldModController.exe`（与以前一模一样），
    轻量版则是 `EndfieldModController-Lite.exe`（不会伪装成完整版）。

    原则：**只有 EMC 自己**在跑才跳过（2026-11-28 用户要求：不再检查游戏本体 / XXMI），
    且绝不为了替换去杀进程；除 `*.exe` 之外什么都不动
    （`config.json` / `runtime\\` / `library\\` / `assets\\` 一律不碰，assets 137 MB 删了要重下）。

    ⚠️ 清理只清**本次要放的形态**：只构建完整版时保留测试目录里的 Lite（反之亦然），
    这样两版可以一直并排放在 modtest 里测；两版都放时照旧清空重建。
    """
    if not sources:
        print("      !! 没有要放的 exe（调用方传了空清单），什么都没动", flush=True)
        return
    if not MODTEST_DIR.is_dir():
        print(f"      跳过：没有测试目录 {MODTEST_DIR}", flush=True)
        return
    running = _running_processes()
    if running:
        # ⚠️ 这里**故意不替换、也不杀进程**（禁止动用户正在用的东西）。但提示要说全：
        # 2026-10-04 就因为只写了"等他退出后重跑本脚本"，我看漏了这句、误判成"脚本静默失败"，
        # 让用户拿着旧版测了半小时。所以补上"不用重新构建、直接把 dist 那份拷过去"这条更省事的路。
        print(f"      ！跳过同步：{', '.join(running)} 正在运行 —— 不替换、也不杀进程", flush=True)
        dist_paths = "、".join(str(src) for src in sources)
        dest_paths = "、".join(str(MODTEST_DIR / src.name) for src in sources)
        print(f"        他关掉之后有两种做法：① 重跑本脚本；"
              f"② **不用重新构建**，直接把 {dist_paths} 复制到 {dest_paths}", flush=True)
        return

    # ① 先清掉**本次要放的形态**的旧 exe（删除类动作：先打印清单，删完**回读**确认）。
    #    另一形态（例如只构建完整版时的 Lite）保留 —— 两版可以并排留在 modtest 里。
    target_editions = {_modtest_edition(src.name) for src in sources}
    stale = sorted(p for p in MODTEST_DIR.glob("*.exe")
                   if _modtest_edition(p.name) in target_editions)
    if stale:
        print(f"      清掉原有 exe（{len(stale)} 个）：{', '.join(p.name for p in stale)}", flush=True)
        for path in stale:
            try:
                path.unlink()
            except OSError as exc:
                print(f"          !! 删不掉 {path.name}: {exc}", flush=True)
        # 只看**本次形态**的残留：另一形态是故意保留的，不能误报成"删不掉"。
        left = sorted(p.name for p in MODTEST_DIR.glob("*.exe")
                      if _modtest_edition(p.name) in target_editions)
        if left:
            print(f"          !! 仍有残留（可能被占用）：{', '.join(left)}", flush=True)
    else:
        print("      测试目录里没有本形态的旧 exe", flush=True)

    # ② 放置。调用方已经把"这次要放哪几份"算好了（`--modtest-both` 时最新版与伪旧版都在
    # 那份清单里；用户 2026-10-03：「这次构建最新版和伪旧版都放进 modtest」—— 两份都在，
    # 方便直接测自更新：跑伪旧版 → 它自己更新成最新版）。
    pieces: list[tuple[str, Path, Path]] = []
    for src in sources:
        if not src.is_file():
            print(f"      !! 要放的 {src.name} 其实不在 dist 里，已跳过", flush=True)
            continue
        kind = artifact
        if artifact == "both":
            kind = "fake-old" if f"-{FAKE_VERSION}-from-" in src.name else "latest"
        pieces.append((kind, src, MODTEST_DIR / src.name))
    if not pieces:
        print("      !! 清单里的 exe 一个都不在 dist 里，什么都没放", flush=True)
        return

    for kind, src, target in pieces:
        shutil.copy2(src, target)
        after = sha256_of(target)
        ok = after == sha256_of(src)
        stamp = time.strftime("%H:%M:%S", time.localtime(target.stat().st_mtime))
        print(f"      放入（{kind}）：{target.name}  {target.stat().st_size:,} B  {stamp}", flush=True)
        print(f"          sha256={after[:20]}…  与 dist 核对={'一致' if ok else '!! 不一致'}", flush=True)
    remaining = sorted(p.name for p in MODTEST_DIR.glob("*.exe"))
    print(f"      现在测试目录里的 exe：{', '.join(remaining) or '(无)'}", flush=True)


def _check_component_version_table_raw(args: list[str]) -> tuple[bool, list[str]]:
    if "--skip-version-table-check" in args:
        return True, ["[组件版本表] 已按 --skip-version-table-check 跳过核对"]
    try:
        result = subprocess.run(
            [sys.executable, "scripts/check_component_versions.py", "--strict"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
    except Exception as exc:  # noqa: BLE001
        return True, [f"[组件版本表] 检查没跑起来（忽略，不阻断构建）: {exc}"]
    lines = ["  " + line for line in (result.stdout or "").strip().splitlines()]
    if result.returncode != 0:
        lines.append(
            "[组件版本表] ⚠ 有组件对不上 —— 常见两种原因，按上面那段提示处理："
            "① 表过期 → 更新 `endfieldmodcontroller/component_versions.json`；"
            "② 离线包过期 → 跑 `python scripts\\build_deps_bundle.py --all-editions` 重打，再重跑本脚本；"
            "**被拦就更新表 + 重打离线包，别用 --skip-version-table-check 绕过**"
            "（那个参数只给离线/临时构建，发版不要用）。**本轮构建已中止**。"
        )
        return False, lines
    return True, lines


def check_component_version_table(args: list[str]) -> bool:
    """发版前核对「随包组件版本表」是不是上游最新。"""
    print("[组件版本表] 核对随包快照 vs 上游最新（联网）…", flush=True)
    ok, lines = _check_component_version_table_raw(args)
    for line in lines:
        print(line, flush=True)
    return ok


def _check_official_candidate_list_raw(args: list[str]) -> tuple[bool, list[str]]:
    if "--skip-official-candidates-check" in args:
        return True, ["[官方候选清单] 已按 --skip-official-candidates-check 跳过核对"]
    try:
        result = subprocess.run(
            [sys.executable, "scripts/check_official_candidates.py", "--strict"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
    except Exception as exc:  # noqa: BLE001
        return True, [f"[官方候选清单] 检查没跑起来（忽略，不阻断构建）: {exc}"]
    lines = ["  " + line for line in (result.stdout or "").strip().splitlines()]
    if result.returncode != 0:
        lines.append(
            "[官方候选清单] ⚠ 清单与官方对不上 —— 跑 python scripts/check_official_candidates.py --update"
            " 更新快照后重跑本脚本；**本轮构建已中止**。"
        )
        return False, lines
    return True, lines


def check_official_candidate_list(args: list[str]) -> bool:
    """发版前核对「官方候选文件清单」是否仍与官方 CDN 一致。"""
    print("[官方候选清单] 核对随包快照 vs 官方 CDN（联网）…", flush=True)
    ok, lines = _check_official_candidate_list_raw(args)
    for line in lines:
        print(line, flush=True)
    return ok


_PREFLIGHT_CACHE_PATH = ROOT / "build" / ".preflight_cache.json"
_PREFLIGHT_TTL_SECONDS = 600.0


def _file_sig(path: Path) -> str:
    try:
        st = path.stat()
        return f"{st.st_size}:{st.st_mtime_ns}"
    except OSError:
        return "missing"


def _preflight_fingerprints() -> dict[str, str]:
    return {
        "component_versions": "|".join([
            _file_sig(ROOT / "endfieldmodcontroller" / "component_versions.json"),
            _file_sig(ROOT / "endfieldmodcontroller" / "characters.json"),
            _file_sig(DIST / "deps-bundle.zip"),
            _file_sig(DIST / "deps-bundle-lite.zip"),
        ]),
        "official_candidates": _file_sig(ROOT / "endfieldmodcontroller" / "official_candidates.json"),
    }


def _read_preflight_cache() -> dict[str, dict[str, object]]:
    import json as _json
    try:
        data = _json.loads(_PREFLIGHT_CACHE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _write_preflight_cache(cache: dict[str, dict[str, object]]) -> None:
    import json as _json
    try:
        _PREFLIGHT_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _PREFLIGHT_CACHE_PATH.write_text(
            _json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def _run_preflight_checks(args: list[str]) -> bool:
    """并发执行 4 项互不依赖的只读前置门禁；日常测试构建 10 分钟内缓存通过的联网校验，--release 永不缓存。"""
    started = time.time()
    is_release = "--release" in args
    force_net = is_release or "--no-preflight-cache" in args
    cache = {} if force_net else _read_preflight_cache()
    sigs = _preflight_fingerprints()
    now = time.time()

    def _cached_ok(key: str, label: str) -> tuple[bool, list[str]] | None:
        entry = cache.get(key)
        if not isinstance(entry, dict):
            return None
        if entry.get("sig") != sigs.get(key):
            return None
        age = now - float(entry.get("checked_at") or 0)
        if age < 0 or age > _PREFLIGHT_TTL_SECONDS:
            return None
        return True, [f"[{label}] {int(age)} 秒前已联网核对通过且本地清单未变，复用结果（--release 强制重查）"]

    comp_cached = None if "--skip-version-table-check" in args else _cached_ok("component_versions", "组件版本表")
    cand_cached = None if "--skip-official-candidates-check" in args else _cached_ok("official_candidates", "官方候选清单")

    print("[预检] 并发校验文档、结构树、组件版本表与官方候选清单…", flush=True)
    tasks = [
        ("文档", None, lambda: _check_docs_raw()),
        ("结构树", None, lambda: _check_structure_raw(args)),
        ("组件版本表", "component_versions",
         (lambda r=comp_cached: r) if comp_cached is not None
         else (lambda: _check_component_version_table_raw(args))),
        ("官方候选清单", "official_candidates",
         (lambda r=cand_cached: r) if cand_cached is not None
         else (lambda: _check_official_candidate_list_raw(args))),
    ]
    results: list[tuple[str, str | None, bool, list[str], bool]] = []
    with ThreadPoolExecutor(max_workers=len(tasks)) as pool:
        futs = [
            (name, cache_key, (cache_key == "component_versions" and comp_cached is not None)
             or (cache_key == "official_candidates" and cand_cached is not None), pool.submit(fn))
            for name, cache_key, fn in tasks
        ]
        for name, cache_key, from_cache, fut in futs:
            ok, lines = fut.result()
            results.append((name, cache_key, ok, lines, from_cache))
    all_ok = True
    warn_count = 0
    cache_dirty = False
    for name, cache_key, ok, lines, from_cache in results:
        for line in lines:
            print(line, flush=True)
        if not ok:
            if is_release or "--strict-preflight" in args:
                all_ok = False
            else:
                warn_count += 1
                print(
                    f"[预检 WARN] {name} 未通过（非发布 beta 构建仅警告，不中止；--release 时会拦截）",
                    flush=True,
                )
        elif cache_key and not from_cache and not is_release:
            cache[cache_key] = {"sig": sigs.get(cache_key, ""), "checked_at": time.time()}
            cache_dirty = True
    if cache_dirty:
        _write_preflight_cache(cache)
    suffix = f"，{warn_count} 项警告已放行" if warn_count else ""
    print(f"[预检] 4 项前置校验完成（{time.time() - started:.1f}s{suffix}）", flush=True)
    return all_ok


def main() -> int:
    _fix_console()
    total_started = time.time()
    args = sys.argv[1:]
    version = read_version()
    if "--release" in args:
        from release_gate import ensure_release_allowed

        ensure_release_allowed("build_release.py --release")
        version = require_release_version(version)
    else:
        version = apply_test_version(version)
    editions = parse_editions(args)
    print(f"== 构建 EndfieldModController {version}（{' + '.join(edition_label(e) for e in editions)}） ==",
          flush=True)
    for edition in editions:
        print(f"   {edition_label(edition)}：dist\\{exe_name(edition)}"
              f"（带版本号副本 {versioned_name(edition, version)}）", flush=True)
    if not _run_preflight_checks(args):
        return 1
    report_version_rule()

    if "full" not in editions:
        print("[0/7] 跳过面板编译（本次只有轻量版，assets/addon/ 不进包）", flush=True)
    elif "--skip-addon" in args:
        print("[0/7] 已按参数跳过面板编译（--skip-addon）", flush=True)
    else:
        print("[0/7] 检查 / 编译统一控制面板（ReShade addon）", flush=True)
        addon_cmd = [sys.executable, "scripts/build_addon.py"]
        if "--force-addon" in args or "--release" in args:
            addon_cmd.append("--force")
        run(addon_cmd, label="编译 ReShade 面板")

    if "--skip-checks" not in args:
        static_checks(tests_mode=("skip" if "--skip-tests" in args
                                        else "full" if "--with-tests" in args else "changed"))
    else:
        print("[1/7] 已按参数跳过静态检查", flush=True)

    print("[2/7] 归置历史产物（旧版 → dist\\_old）+ 清理非构建产物", flush=True)
    archive_old_exes(version)
    clean_dist_extras()

    print("[3/7] 构建最新版", flush=True)
    clean_flag = ["--clean"] if ("--clean" in args or "--release" in args) else []
    for edition in editions:
        # 面板与前端已在前面校验/构建完毕，这里跳过重复编译；日常构建复用 PyInstaller 缓存
        run([sys.executable, "scripts/build_exe.py", "--skip-addon", "--skip-frontend",
             *clean_flag, "--edition", edition],
            label=f"构建最新版（{edition_label(edition)}）")
        latest = DIST / exe_name(edition)
        if not latest.is_file():
            raise SystemExit(f"!! 没找到 dist/{exe_name(edition)}")
        shutil.copy2(latest, DIST / versioned_name(edition, version))

    # ⚠️ **伪旧版改为按需构建**（2026-10-03 提速）：它跟"最新版"跑的是**同一套 PyInstaller**，
    # 只是把 version.py 临时改成 0.1.9 再打一次 —— 实测整整 **19.3 秒**，
    # 而绝大多数构建根本不需要它（只有要测自更新时才要）。
    # 需要时用 `--with-fake-old`（或 `--modtest-fake-old`，它隐含需要伪旧版）。
    # ⚠️ **`--modtest-both` 也必须触发伪旧版构建**（2026-10-04 修）：它的语义就是
    # "最新版 + 伪旧版**各放一份**进 modtest"（见第 6 步），而原来这里的判据漏了它 ——
    # 结果传了 `--modtest-both` 却只构建最新版，第 6 步打印一句"找不到伪旧版"就过去了，
    # **用户想测自更新时 modtest 里根本没有那个伪旧版**（表面成功、实际少做一半）。
    need_fake_old = (("--with-fake-old" in args) or ("--modtest-fake-old" in args)
                     or ("--modtest-both" in args))
    if need_fake_old:
        print("[4/7] 构建伪旧版", flush=True)
        for edition in editions:
            build_fake_old(version, edition)
    else:
        for edition in editions:
            existing_fake = DIST / fake_old_name(edition, version)
            if existing_fake.is_file():
                print(f"[4/7] 跳过{edition_label(edition)}伪旧版"
                      f"（已有 {existing_fake.name}；要重建加 --with-fake-old）", flush=True)
            else:
                print(f"[4/7] 跳过{edition_label(edition)}伪旧版（要测自更新请加 --with-fake-old）",
                      flush=True)

    if need_fake_old:
        print("[5/7] 把最新版放回 dist（伪旧版构建时临时占用过同名文件）", flush=True)
        for edition in editions:
            shutil.copy2(DIST / versioned_name(edition, version), DIST / exe_name(edition))
    else:
        print("[5/7] 跳过放回最新版（未构建伪旧版，dist 中最新版无需重拷）", flush=True)

    print("[6/7] 同步测试产物到 modtest（先清掉原有的 exe）", flush=True)
    if "--skip-modtest" in args:
        print("      已按参数跳过（--skip-modtest）", flush=True)
    else:
        # 这次要放哪几份：默认最新版；`--modtest-fake-old` 改放伪旧版；`--modtest-both`
        # 两者各一份（用户 2026-10-03：「这次构建最新版和伪旧版都放进 modtest」）。
        # `--all-editions` 时每个形态各算一份，所以清单按 editions 展开。
        if "--modtest-fake-old" in args:
            artifact = "fake-old"
            wanted = [fake_old_name(edition, version) for edition in editions]
        elif "--modtest-both" in args:
            artifact = "both"
            wanted = [name for edition in editions
                      for name in (exe_name(edition), fake_old_name(edition, version))]
        else:
            artifact = "latest"
            wanted = [exe_name(edition) for edition in editions]
        for name in wanted:
            if not (DIST / name).is_file():
                hint = "（要先加 --with-fake-old 构建）" if FAKE_VERSION in name else ""
                print(f"      !! 找不到 {DIST / name}{hint}，跳过这一份", flush=True)
        sync_to_modtest([DIST / name for name in wanted], artifact=artifact)

    # 记录**实际内嵌的版本**（2026-10-06 加）：`prepare_release.py` 靠它核对
    # "要发布的这个 exe 到底自称哪一版"。v1.0.19 出过一次事故：exe 是用 `1.0.19-beta`
    # 构建的、发版后才把源码版本号收成正式号 ⇒ 发出去的 exe 自称 beta ⇒
    # 用户装上后自更新**无限提示**（「一直让我重启并更新，重启后还是 beta 版」）。
    # 两版各写各的文件（见 `build_info_path`）：`--all-editions` 时谁都不会覆盖对方；
    # 单独建轻量版时也**不动** `build-info.json`（否则发版闸会拿 Lite 的版本去核对完整版）。
    for edition in editions:
        record_build_info(edition, version)

    print("[7/7] 产物清单", flush=True)
    products: list[Path] = []
    for edition in editions:
        products += [DIST / exe_name(edition), DIST / versioned_name(edition, version),
                     DIST / fake_old_name(edition, version), ROOT / fake_old_name(edition, version)]
    for item in products:
        if item.is_file():
            stamp = time.strftime("%H:%M:%S", time.localtime(item.stat().st_mtime))
            print(f"      {item}  {item.stat().st_size:,} B  {stamp}", flush=True)
            print(f"          sha256={sha256_of(item)[:20]}…", flush=True)
        else:
            print(f"      !! 缺失 {item}", flush=True)
    if OLD_DIR.is_dir():
        olds = sorted(OLD_DIR.glob("*.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
        if olds:
            preview = ", ".join(p.name for p in olds[:3])
            more = f" 等（共 {len(olds)} 个）" if len(olds) > 3 else f"（共 {len(olds)} 个）"
            print(f"      dist\\_old 已归置：{preview}{more}", flush=True)
    # 可选：把"这一版构建时的环境"留一份快照（推 main 时 `scripts/push.py` 会自动做，这里供手动）
    if "--snapshot" in args:
        print("[8/8] 快照当前状态（--snapshot）", flush=True)
        try:
            run([sys.executable, "scripts/snapshot.py", "--label", version], label="状态快照")
        except SystemExit as exc:      # 快照失败不影响产物
            print(f"      !! 快照失败（产物不受影响）：{exc}", flush=True)

    # ★ **构建完成即推 main**（2026-10-06 用户要求：
    #   「以后构建（哪怕是测试版），流程都要固化推 main」）——
    #   原因：要**两台电脑合作**，main 必须始终等于"刚构建过的那份源码"，
    #   否则另一台机器拉下来的是旧的。`push.py` 会**先做状态快照**（快照失败就不推），
    #   所以这里直接调它是安全的；它**只推 main、不发 Release**。
    #   想跳过（例如离线构建）用 `--no-push`。
    if "--no-push" in args:
        print("\n[9/9] 已按要求跳过推 main（--no-push）", flush=True)
    else:
        print("\n[9/9] 推 main（构建完成自动推送，另一台机器据此拿到同一份源码）", flush=True)
        branch = (subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(ROOT),
                                 capture_output=True, text=True).stdout or "").strip() or "main"
        print(f"      推的是当前分支：{branch}", flush=True)
        pushed = subprocess.run([sys.executable, "scripts/push.py", "--branch", branch], cwd=str(ROOT))
        if pushed.returncode != 0:
            print("!! 推 main 失败 —— 本地已构建但远端可能落后，请检查后手动重跑 "
                  "`python scripts/push.py`", flush=True)
            return pushed.returncode
        print("      已推 main ✓（注意：**没有**发 Release —— 发版仍需明确指示）", flush=True)

    print(f"\n总耗时：{time.time() - total_started:.1f}s", flush=True)
    print("下一步：要发布就跑 `python scripts/prepare_release.py`（备齐附件并打印上传指引）。", flush=True)
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
