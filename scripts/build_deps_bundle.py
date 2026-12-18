#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""打一个**离线依赖包**（`deps-bundle.zip`）—— 给连不上 GitHub 的机器应急用。

用户 2026-10-12 定的形态：

* **不进 Release**（不随附件发布，也不进 CI）—— 只在需要时本地构建一次；
* 分发渠道 = **QQ 群**（群号见 README / AGENTS.md），定位是"**无法使用 GitHub 时的应急方案**"；
* **含 AGPL 组件时按它的再分发条件处理**（2026-10-12 用户要求"poser 指明源码地址"
  之后就是这么做事的）：包内 `licenses/` 放许可全文，说明里写清源码从哪取 —— 见 `LICENSES`
  与 `POSER_SOURCE_NOTE`。

用法：

    python scripts/build_deps_bundle.py                 # 下载/收集 + 打包（完了**会自动放一份进 modtest**）
    python scripts/build_deps_bundle.py --out D:\\xx.zip
    python scripts/build_deps_bundle.py --skip-modtest  # 不同步进测试目录
    python scripts/build_deps_bundle.py --edition lite  # 轻量版：不含任何 ReShade 链路的东西

产出：`dist\\deps-bundle.zip`（+ `.sha256`），另外**默认复制一份进 `modtest`** —— 用户 2026-10-14：
「**以后离线包也放 modtest**」（在 modtest 里测"离线导入"时手边就有）。包内结构见
`endfieldmodcontroller/offline_deps.py` 的模块说明；导入入口在依赖页「导入依赖包…」。

`--edition lite`（轻量版离线包，产物 `dist\\deps-bundle-lite.zip`）**不含**：

* ReShade 链路组件：ReShade 底座、DLSS5-Feeder、iMMERSE；
* 随包资产段里的 ReShade 资产组：`assets/dlss5/*`、`assets/nvngx/*`、`assets/addon/*`。

服装 Mod（XXMI / XXMI-Libs / EFMI）、Endfield Poser、
**Streamline 运行库**（游戏自带 DLSS 的启动修复，不依赖 ReShade）与
`assets/rabbitfx` 等**照旧保留** —— 轻量版只是去掉了 ReShade 那一条链。
另外轻量版的包体**默认不补足**到 325 MB（那个下限是给完整版发群文件用的，小了反而好传）。

**许可与再分发**（逐项记在 manifest 的 `license` 字段 + 包内 `licenses/`）：

* `Endfield Poser` —— **AGPL-3.0**：允许再分发（附许可全文 + 源码途径，包内已做）；
* `Streamline 运行库` —— NVIDIA SDK 条款：**只放运行所需的 9 个 dll**，不整包；
* `VC++ 运行库` —— 微软条款，必须跑官方安装器，**不入包**。

VC++ 运行库在离线机器上仍需联网安装（界面会如实标出缺哪一项）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from endfieldmodcontroller import dependencies, dlss5_fetcher, github, runtime_deps, updates  # noqa: E402

DIST = ROOT / "dist"
ASSETS = ROOT / "assets"
DEPS_CACHE = DIST / "_deps_cache"
BUNDLE_NAME = "deps-bundle.zip"
MANIFEST_NAME = "manifest.json"
README_NAME = "离线包说明.txt"
#: 形态 → 包名（完整版沿用历史名；轻量版另起一个，两个包可以各自分发）。
EDITIONS: tuple[str, ...] = ("full", "lite")
BUNDLE_NAMES: dict[str, str] = {"full": BUNDLE_NAME, "lite": "deps-bundle-lite.zip"}
#: 轻量版**不收**的资产组（`assets/<组>/...`）—— 与 `build_assets_bundle.py`、
#: `build_exe.py` 是同一批：Lite 运行期走不到 ReShade 链路。
RESHADE_ASSET_GROUPS: tuple[str, ...] = ("addon", "dlss5", "nvngx")
#: 轻量版**不收**的组件（ReShade 底座 / 它的插件与 shader）。它们都只为 ReShade 链路服务：
#: ReShade=底座、DLSS5-Feeder=喂帧插件、iMMERSE=ReShade shader。
#: ⚠️ **Streamline 不在这个名单里**：它是游戏自带 DLSS 的运行库修复（游戏自带的太旧会让
#: 终末地启动几十秒就退），与 ReShade 注入无关 —— 轻量版同样需要它，否则遇到那台机器
#: 就只能联网修、离线包帮不上忙。
#: 服装 Mod（XXMI / XXMI-Libs / EFMI）、Poser 也不在此列 —— 轻量版保留它们。
RESHADE_DEPS: tuple[str, ...] = ("ReShade", "DLSS5-Feeder", "iMMERSE")
#: 包体下限（MB）：用户 2026-10-12「325 可以发出去 …… 如果不足 325 补足」——
#: QQ 群分发以 325 MB 这个尺寸实测可行，所以不足就追加 `_padding.bin`（导入时被忽略）。
DEFAULT_MIN_SIZE_MB = 325

#: (key, 说明, 许可) —— key 与 `offline_deps` 的索引键、以及各安装链路的查表键一致。
#: ⚠️ **许可分两类**（2026-10-12 逐一查证，不再凭印象）：
#:   * MIT / BSD 系（XXMI / Libs / EFMI / ReShade / Feeder / iMMERSE / **Streamline**）——
#:     允许再分发，条件是**保留版权与许可声明**（所以包内 `licenses/` 放各自许可文本）；
#:   * **AGPL-3.0（Endfield Poser）**——同样**允许再分发**，但除许可全文外还必须
#:     **给出对应源码的获取途径**（用户 2026-10-12：「poser 指明源码地址」）。包内说明里写。
LICENSES: dict[str, str] = {
    "XXMI": "MIT",
    "XXMI-Libs": "MIT",
    "EFMI": "MIT",
    "ReShade": "BSD-3-Clause",
    "DLSS5-Feeder": "见上游仓库说明",
    "iMMERSE": "MIT",
    "Streamline": "MIT（Copyright (c) 2023 NVIDIA CORPORATION）",
    "Poser": "AGPL-3.0（源码见包内说明）",
    "EFF": "AGPL-3.0（源码见包内说明）",
}

#: AGPL-3.0 的 Poser / EFF：包内必须带上"源码在哪"（AGPL 的再分发义务）。
POSER_SOURCE_NOTE = (
    "Endfield Poser（AGPL-3.0）源码与许可：\n"
    "  · 上游：https://github.com/OedoSoldier/Endfield-Poser （fork 自 honxi1/Endfield-Poser）\n"
    "  · 本包内对应的安装包版本见 manifest.json 的 deps.Poser.version\n"
    "  · AGPL-3.0 全文见本包 licenses/AGPL-3.0.txt\n"
    "  按 AGPL-3.0 §4/§6：本包只做原样搬运（未修改任何文件），版权归原作者；\n"
    "  需要对应源码请从上面的地址按同版本获取。\n"
    "\n"
    "EFF / Endfield Framework（AGPL-3.0）源码与许可：\n"
    "  · 上游：https://github.com/ssice-a/EFF\n"
    "  · 本包内对应的安装包版本见 manifest.json 的 deps.EFF.version\n"
    "  · AGPL-3.0 全文见本包 licenses/EFF-AGPL-3.0.txt\n"
    "  按 AGPL-3.0 §4/§6：本包只做原样搬运（未修改任何文件），版权归原作者；\n"
    "  需要对应源码请从上面的地址按同版本获取。\n"
)

def _log(message: str) -> None:
    print(f"[deps] {message}", flush=True)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _reuse_from_previous_bundle(name: str, target: Path, edition: str) -> bool:
    """从**现有的离线包**里捞出同名原件（重打时只有变了的组件需要联网）。

    包是 `ZIP_STORED`（原样存储），`deps/<文件名>` 直接能读出来。
    """
    src = DIST / BUNDLE_NAMES.get(edition, BUNDLE_NAME)
    if not src.is_file():
        return False
    try:
        with zipfile.ZipFile(src) as archive:
            member = next((item for item in archive.namelist()
                           if item.replace("\\", "/") == f"deps/{name}"), "")
            if not member:
                return False
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as reader, open(target, "wb") as writer:
                shutil.copyfileobj(reader, writer, 1 << 20)
    except (OSError, KeyError, zipfile.BadZipFile):
        return False
    return target.is_file() and target.stat().st_size > 0


def _cache_index() -> dict[str, dict[str, Any]]:
    path = DEPS_CACHE / "index.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _cache_remember(key: str, version: str, source: Path) -> None:
    """缓存按 **组件 key + 版本** 记账（不是按文件名）：版本没变就复用，上游改了文件名也不重下。"""
    try:
        DEPS_CACHE.mkdir(parents=True, exist_ok=True)
        target = DEPS_CACHE / source.name
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
        index = _cache_index()
        if key:
            index[str(key)] = {"version": str(version or "").lstrip("vV"),
                              "asset": target.name}
            (DEPS_CACHE / "index.json").write_text(
                json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def _previous_manifest_entry(key: str, edition: str) -> dict[str, Any]:
    src = DIST / BUNDLE_NAMES.get(edition, BUNDLE_NAME)
    if not src.is_file():
        return {}
    try:
        with zipfile.ZipFile(src) as archive:
            data = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
        return dict(((data.get("deps") or {}).get(key) or {}))
    except (OSError, KeyError, UnicodeDecodeError, json.JSONDecodeError, zipfile.BadZipFile):
        return {}


def _verify_or_drop(target: Path, digest: str) -> bool:
    expected = str(digest or "").split(":")[-1].strip().lower()
    if expected and sha256_of(target) != expected:
        target.unlink(missing_ok=True)
        return False
    return True


def _fetch(url: str, target: Path, *, digest: str = "", label: str = "",
           edition: str = "full", download: bool = True,
           key: str = "", version: str = "") -> bool:
    """下载一个原件（带 sha256 校验）；失败返回 False，不抛。

    缓存规则（2026-12-15 用户纠正）：**只看版本，不看文件名** —— 上游同一版本换了资产名
    也不该重下；版本变了才联网。缓存记账在 `dist/_deps_cache/index.json`（key → 版本/文件名）。
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and target.stat().st_size and _verify_or_drop(target, digest):
        _log(f"{label or target.name}：本机已有，跳过下载")
        _cache_remember(key, version, target)
        return True
    want_ver = str(version or "").lstrip("vV")
    # ① 缓存里同 key 同版本（文件名可以不同）
    cached_entry = _cache_index().get(key) if key else None
    if cached_entry and str(cached_entry.get("version") or "").lstrip("vV") == want_ver:
        cached = DEPS_CACHE / str(cached_entry.get("asset") or "")
        if cached.is_file() and cached.stat().st_size:
            shutil.copy2(cached, target)
            if _verify_or_drop(target, digest):
                _log(f"{label or target.name}：版本未变（{want_ver}），命中本地缓存（不重新下载）")
                return True
            cached.unlink(missing_ok=True)
    # ② 同名缓存 / 旧离线包里同版本（即使旧包文件名不同）
    candidate = DEPS_CACHE / target.name
    if candidate.is_file() and candidate.stat().st_size:
        shutil.copy2(candidate, target)
        if _verify_or_drop(target, digest):
            _log(f"{label or target.name}：命中本地缓存（不重新下载）")
            _cache_remember(key, version, target)
            return True
        candidate.unlink(missing_ok=True)
    prev = _previous_manifest_entry(key, edition) if key else {}
    reuse_name = target.name
    if (prev and str(prev.get("version") or "").lstrip("vV") == want_ver
            and prev.get("asset")):
        reuse_name = str(prev.get("asset"))
    if _reuse_from_previous_bundle(reuse_name, target, edition):
        if _verify_or_drop(target, digest):
            _log(f"{label or target.name}：版本未变（{want_ver}），从现有离线包复用（不重新下载）")
            _cache_remember(key, version, target)
            return True
        # 版本相同但旧包里的副本不符 → 尝试当前文件名
        if reuse_name != target.name and _reuse_from_previous_bundle(target.name, target, edition):
            if _verify_or_drop(target, digest):
                _cache_remember(key, version, target)
                return True
    if not download:
        _log(f"!! {label or target.name}：本机缓存与旧离线包都没有")
        return False
    _log(f"{label or target.name}：下载 {url}")
    try:
        dependencies._http_get(url, target, expected_sha256=digest, log=_log)
    except Exception as exc:  # noqa: BLE001
        _log(f"!! 下载失败：{exc}")
        return False
    if target.is_file() and target.stat().st_size:
        _cache_remember(key, version, target)
        return True
    return False


def _license_text(repo: str) -> str:
    """取仓库许可全文（走 GitHub API —— 网页被加速器劫持时 API 仍然通）。"""
    import base64

    try:
        data = github.api_get(f"https://api.github.com/repos/{repo}/license")
        content = str((data or {}).get("content") or "")
        if content:
            return base64.b64decode(content).decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001
        return (f"（没能自动取到许可全文：{exc}）\n"
                f"许可全文请见 https://github.com/{repo}\n")
    return f"许可全文请见 https://github.com/{repo}\n"


def collect(dest: Path, *, download: bool = True,
            edition: str = "full") -> dict[str, dict[str, Any]]:
    """把各组件原件收进 `dest/`，返回清单条目（key → 条目）。

    `edition="lite"` 时**跳过 ReShade 那一整条链**（`RESHADE_DEPS`）：ReShade 底座、
    DLSS5-Feeder、iMMERSE —— 轻量版运行期根本不会用到它们，收进包里只是把包撑大、
    并在离线导入时让人以为"这东西装了"。Streamline **不跳过**（游戏自带 DLSS 的启动
    修复，与 ReShade 无关）。
    """
    dest.mkdir(parents=True, exist_ok=True)
    def fetch(url: str, target: Path, *, digest: str = "", label: str = "",
              key: str = "", version: str = "") -> bool:
        """把 edition 透传给 _fetch（重打时据它去现有离线包里找可复用的原件）。"""
        return _fetch(url, target, digest=digest, label=label, edition=edition,
                      download=download, key=key, version=version)
    entries: dict[str, dict[str, Any]] = {}
    with_reshade = edition == "full"

    def record(key: str, path: Path, version: str, source: str, *, extra: dict | None = None) -> None:
        entries[key] = {
            "asset": path.name,
            # ⚠️ 版本号**统一不带 `v` 前缀**（2026-10-14 修）：上游 tag 有的带 v（`v2.4.6`）、
            #    有的是从资产文件名解析出来的（`0.2.2`），不统一会让 manifest 里一半带 v
            #    一半不带（用户在离线包清单里看到 `vv2.4.6` 就是这么来的）。
            #    比较一律交给 `version.parse_version`（它本来就兼容 `v` 前缀）。
            "version": str(version).strip().lstrip("vV"),
            "size": path.stat().st_size,
            "sha256": sha256_of(path),
            "source": source,
            "license": LICENSES.get(key, ""),
        }
        if extra:
            entries[key].update(extra)
        _log(f"  ✓ {key}: {path.name}（{path.stat().st_size / 1048576:.1f} MB，{version}）")

    # ---- GitHub 上的三个内置组件（XXMI / XXMI-Libs / EFMI）
    plans = (
        ("XXMI", runtime_deps.XXMI_REPO, runtime_deps.XXMI_ASSET_PATTERN, False),
        ("XXMI-Libs", runtime_deps.XXMI_LIBS_REPO, runtime_deps.XXMI_LIBS_ASSET_PATTERN, False),
        ("EFMI", runtime_deps.EFMI_REPO, runtime_deps.EFMI_ASSET_PATTERN, False),
    )
    for key, repo, pattern, pre in plans:
        try:
            url, version, asset_name, digest = runtime_deps._latest_release_asset(
                repo, pattern, include_prerelease=pre)
        except Exception as exc:  # noqa: BLE001
            _log(f"!! {key}：查不到上游（{exc}）")
            continue
        if key == "XXMI-Libs":
            xxmi_libs_version = version
        target = dest / asset_name
        if not fetch(url, target, digest=digest, label=key, key=key, version=version):
            continue
        if target.is_file():
            record(key, target, version, f"https://github.com/{repo}")
    # XXMI-Libs 还需要它自己的 Manifest.json（离线导入那条链路要用）
    # ⚠️ 必须与 XXMI-Libs 的版本**配套**：旧离线包里可能留着上一代的 Manifest.json，
    #    与新 DLL 签名不匹配时 XXMI Launcher 会报「3dmloader.dll 签名无效 / 软件包已损坏」。
    try:
        release = runtime_deps._release_info(runtime_deps.XXMI_LIBS_REPO)
        manifest_url = runtime_deps._asset_url(release, "Manifest.json")
        manifest_asset = next((item for item in (release.get("assets") or [])
                               if str(item.get("name") or "") == "Manifest.json"), {})
        manifest_digest = str(manifest_asset.get("digest") or "")
        manifest_target = dest / "Manifest.json"
        want_ver = str(locals().get("xxmi_libs_version") or "").lstrip("vV")
        cached_entry = _cache_index().get("XXMI-Libs-Manifest") or {}
        cached_file = DEPS_CACHE / str(cached_entry.get("asset") or "")
        if (str(cached_entry.get("version") or "").lstrip("vV") == want_ver
                and cached_file.is_file()):
            shutil.copy2(cached_file, manifest_target)
            if not _verify_or_drop(manifest_target, manifest_digest):
                cached_file.unlink(missing_ok=True)
                raise RuntimeError("缓存里的 Manifest.json 哈希与上游发布不符")
            _log("XXMI-Libs Manifest.json：版本未变且哈希一致，命中本地缓存（不重新下载）")
        else:
            _log(f"XXMI-Libs Manifest.json：下载 {manifest_url}")
            dependencies._http_get(manifest_url, manifest_target,
                                    expected_sha256=manifest_digest, log=_log)
            if not _verify_or_drop(manifest_target, manifest_digest):
                raise RuntimeError("下载的 Manifest.json 哈希与上游发布不符")
            _cache_remember("XXMI-Libs-Manifest", want_ver, manifest_target)
        try:
            got = json.loads(manifest_target.read_text(encoding="utf-8")).get("version")
        except (OSError, json.JSONDecodeError):
            got = ""
        if want_ver and str(got or "").lstrip("vV") != want_ver:
            raise RuntimeError(f"Manifest.json 版本（{got}）与包版本（{want_ver}）不一致")
        record("XXMI-Libs-Manifest", manifest_target, want_ver or str(got or ""),
               f"https://github.com/{runtime_deps.XXMI_LIBS_REPO}")
    except Exception as exc:  # noqa: BLE001
        _log(f"!! XXMI-Libs 的 Manifest.json 没拿到：{exc}")

    # ---- ReShade 链路的三个组件（底座 / 喂帧插件 / iMMERSE shader）
    #      轻量版整块跳过：Lite 不注入 ReShade，收了也用不上。
    if not with_reshade:
        _log("轻量版：跳过 ReShade 链路组件（ReShade / DLSS5-Feeder / iMMERSE）")
    else:
        # ReShade 底座（reshade.me 的 Addon 安装器）
        try:
            version = dlss5_fetcher.reshade_latest_version(_log)
            name = f"ReShade_Setup_{version}_Addon.exe"
            target = dest / name
            url = dlss5_fetcher.RESHADE_ASSET_URL.format(version=version)
            if fetch(url, target, label="ReShade", key="ReShade", version=version) and target.is_file():
                record("ReShade", target, version, dlss5_fetcher.RESHADE_HOMEPAGE)
        except Exception as exc:  # noqa: BLE001
            _log(f"!! ReShade：{exc}")

        # DLSS5-Feeder
        try:
            release = github.releases_latest(dlss5_fetcher.FEEDER_REPO)
            tag = str(release.get("tag_name") or "")
            asset = dlss5_fetcher._pick_asset(release, "DLSS5-Feeder", ".zip")
            if not asset:
                raise RuntimeError("release 里没有 zip")
            name = str(asset.get("name") or "DLSS5-Feeder.zip")
            target = dest / name
            url = str(asset.get("browser_download_url") or "")
            if fetch(url, target, digest=str(asset.get("digest") or ""),
                     label="DLSS5-Feeder", key="DLSS5-Feeder", version=tag) and target.is_file():
                record("DLSS5-Feeder", target, tag, f"https://github.com/{dlss5_fetcher.FEEDER_REPO}")
        except Exception as exc:  # noqa: BLE001
            _log(f"!! DLSS5-Feeder：{exc}")

        # iMMERSE（无 release，走 codeload 分支 zip）
        try:
            revision = github.latest_commit(dlss5_fetcher.IMMERSE_REPO, dlss5_fetcher.IMMERSE_BRANCH)[:12]
            name = f"iMMERSE-{revision}.zip"
            target = dest / name
            url = (f"https://codeload.github.com/{dlss5_fetcher.IMMERSE_REPO}"
                   f"/zip/refs/heads/{dlss5_fetcher.IMMERSE_BRANCH}")
            if fetch(url, target, label="iMMERSE", key="iMMERSE", version=revision) and target.is_file():
                record("iMMERSE", target, revision, f"https://github.com/{dlss5_fetcher.IMMERSE_REPO}")
        except Exception as exc:  # noqa: BLE001
            _log(f"!! iMMERSE：{exc}")

    # ---- Endfield Poser（AGPL-3.0）：**允许再分发**，条件是附许可全文 + 保留版权 + 给出源码途径
    #      （用户 2026-10-12：「poser 指明源码地址」）。包内 `licenses/` 与说明里都写了。
    try:
        url, version, asset_name, digest = runtime_deps._latest_release_asset(
            runtime_deps.POSER_REPO, runtime_deps.POSER_ASSET_PATTERN, include_prerelease=True)
        target = dest / asset_name
        if fetch(url, target, digest=digest, label="Poser", key="Poser", version=version) and target.is_file():
            record("Poser", target, version, f"https://github.com/{runtime_deps.POSER_REPO}")
    except Exception as exc:  # noqa: BLE001
        _log(f"!! Poser：{exc}")

    # ---- EFF（Endfield Framework，AGPL-3.0）：**允许再分发**，附许可全文 + 源码途径
    try:
        url, version, asset_name, digest = runtime_deps._latest_release_asset(
            runtime_deps.EFF_REPO, runtime_deps.EFF_ASSET_PATTERN, include_prerelease=False)
        target = dest / asset_name
        if fetch(url, target, digest=digest, label="EFF", key="EFF", version=version) and target.is_file():
            record("EFF", target, version, f"https://github.com/{runtime_deps.EFF_REPO}")
    except Exception as exc:  # noqa: BLE001
        _log(f"!! EFF：{exc}")

    # ---- 乳摇 SecondaryMotion（插件管理器 + 插件 DLL；上游仓库 release 的 ZH 包）
    #   离线导入后直接装进 runtime/secondary_motion，依赖页不再显示缺少乳摇。
    try:
        repo = "Sp1cHless/Arknights-Endfield-Plugin-Secondary-bodyphysics"
        release = github.releases_latest(repo)
        assets = [item for item in (release.get("assets") or [])
                  if str(item.get("name") or "").lower().endswith(".zip")
                  and "-zh-" in str(item.get("name") or "").lower()]
        if not assets:
            raise RuntimeError("release 里没有 ZH 版 zip")
        asset = max(assets, key=github.asset_sort_key)
        asset_name = str(asset.get("name") or "SecondaryMotion.zip")
        match = __import__("re").search(r"[vV](\d+(?:\.\d+)+)", asset_name)
        version = match.group(1) if match else str(release.get("tag_name") or "")
        target = dest / asset_name
        url = str(asset.get("browser_download_url") or "")
        if fetch(url, target, digest=str(asset.get("digest") or ""),
                 label="SecondaryMotion", key="SecondaryMotion", version=version) and target.is_file():
            record("SecondaryMotion", target, version, f"https://github.com/{repo}")
    except Exception as exc:  # noqa: BLE001
        # 离线/断网时也能从上一份离线包或缓存里认出它（文件名带版本号）
        reused = False
        for cached in sorted(DEPS_CACHE.glob("ShakingBreastManager-v*-ZH-win-x64.zip")):
            target = dest / cached.name
            shutil.copy2(cached, target)
            match = __import__("re").search(r"[vV](\d+(?:\.\d+)+)", cached.name)
            record("SecondaryMotion", target, match.group(1) if match else "",
                   "https://github.com/Sp1cHless/Arknights-Endfield-Plugin-Secondary-bodyphysics")
            reused = True
            break
        if not reused:
            _log(f"!! SecondaryMotion：{exc}")

    # ---- Streamline 运行库（**MIT**，2026-10-12 查证 license.txt 原文）：9 个 dll 可以随包。
    #      ⚠️ 只打**本机已抽取的那 9 个 dll**（≈11 MB）—— 上游 SDK 本体 263 MB，进包会把包撑到
    #      600 MB，群里根本发不出去。条目里标 `kind: streamline-dlls`，安装侧据此直接落位。
    #      ★ 两个形态**都收**：Streamline 是游戏自带 DLSS 的运行库修复（游戏自带太旧会让
    #      终末地启动几十秒就退），与 ReShade 注入无关 —— 轻量版也要能离线修这台机器。
    try:
        installed = ROOT / "runtime" / "streamline"
        marker_path = installed / ".endfieldmodcontroller_builtin.json"
        version = ""
        if marker_path.is_file():
            version = str(json.loads(marker_path.read_text(encoding="utf-8")).get("version") or "")
        missing_dlls = [name for name in runtime_deps.STREAMLINE_WANTED
                        if not (installed / name).is_file()]
        if missing_dlls:
            _log(f"!! Streamline：本机 runtime\\streamline 里缺 {len(missing_dlls)} 个 dll，跳过"
                 f"（先在依赖页把 Streamline 装好再打包）")
        else:
            target = dest / f"streamline-runtime-{version.lstrip('v') or 'unknown'}.zip"
            with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as packed:
                for name in runtime_deps.STREAMLINE_WANTED:
                    packed.write(installed / name, name)
            record("Streamline", target, version, "https://github.com/NVIDIA-RTX/Streamline",
                   extra={"kind": "streamline-dlls"})
    except Exception as exc:  # noqa: BLE001
        _log(f"!! Streamline：{exc}")

    return entries


def _readme(entries: dict[str, dict[str, Any]], edition: str = "full") -> str:
    lite = edition == "lite"
    lines = [
        "EndfieldModController —— 离线依赖包（应急用）",
        "=" * 46,
        "",
        f"形态：{'轻量版（Lite，不含任何 ReShade 链路组件）' if lite else '完整版（Universal）'}",
        "",
        "用途：给**连不上 GitHub / reshade.me** 的机器一次性带上所有可再分发的依赖。",
        "用法：把它放进管理器「依赖」页 → 顶部「导入依赖包…」，导入后点一次「一键启动」即可自动配置。",
        "",
        "本包**不随 Release 发布**，只作应急搬运；组件版权与许可归各自作者所有。",
        "如各作者不希望被这样分发，请联系我们，会立即停止分发并删除。",
        "",
        "包含：",
    ]
    for key, entry in sorted(entries.items()):
        lines.append(f"  · {key} {entry.get('version') or ''}"
                     f"（{entry.get('asset')}，{(entry.get('size') or 0) / 1048576:.1f} MB，"
                     f"许可 {entry.get('license') or '见上游'}）")
    lines += [
        "",
        "另外，包内的随包资产段（`assets\\`）会一并落地到程序目录，其中有：",
    ]
    if lite:
        # 轻量版的资产段里**没有**任何 ReShade 东西（见 RESHADE_ASSET_GROUPS），说明不能照搬。
        lines.append("  · 轻量版**不含** ReShade 的资产组（nvngx 运行库 / dlss5 组件与 shader / 面板 addon）")
    else:
        lines.append("  · DLSS 运行库分卷（nvngx）、DLSS5 组件与 shader（dlss5）、随包 ReShade 面板 addon、")
    lines += [
        "  · **EFMI RabbitFX（前置，随包 v2.8）** —— 展开到 <Mod 库>\\_deps\\RabbitFX。",
        "",
        "**不包含**：",
        "  · VC++ 运行库（微软条款：必须跑官方安装器；多数机器本来就有）——",
        "    缺的话可在依赖页让程序检测并引导安装，或从微软官网下载 vc_redist.x64.exe。",
        "",
        "说明：包内若有一个 `_padding.bin`，它只是把包体补到便于分发的体积（完整版默认约 325 MB，",
        "      轻量版默认不补），导入时会被完全忽略，不参与任何校验。",
        "",
        "许可与来源（本包只做**原样搬运**，未修改任何组件）：",
        "  · 各组件版权归各自作者所有；许可证全文见本包 licenses\\ 目录；",
        "  · 包内各文件的版本与 sha256 见 manifest.json；",
        "  · 若任一作者不希望被这样分发，请联系我们，会立即停止分发并删除。",
        "",
        POSER_SOURCE_NOTE,
        f"构建时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    return "\n".join(lines) + "\n"


def _pad_to_min_size(path: Path, min_mb: int) -> int:
    """包体不足 `min_mb` 时**补足**（用户 2026-10-12：「如果不足 325 补足」）。

    实现在 zip 里追加一个 **`_padding.bin`**（零字节，ZIP_STORED 流式写入 —— 不会把几百 MB
    读进内存）。为什么这样做是安全的：导入侧 `offline_deps.inspect_deps_bundle()` 只校验
    `manifest.json` **声明的**那些文件、`import_deps_bundle()` 也只落 `deps/` 前缀的条目，
    根目录这个填充文件两边都会被忽略（包里说明写明了它是干什么的）。

    返回补进去的字节数（0 = 本来就不缺）。
    """
    size = path.stat().st_size
    target = int(min_mb) * 1048576
    if min_mb <= 0 or size >= target:
        return 0
    need = target - size
    chunk = b"\0" * (1 << 20)
    with zipfile.ZipFile(path, "a", compression=zipfile.ZIP_STORED) as archive:
        with archive.open("_padding.bin", "w") as handle:
            remaining = need
            while remaining > 0:
                piece = chunk if remaining >= len(chunk) else chunk[:remaining]
                handle.write(piece)
                remaining -= len(piece)
    _log(f"包体不足 {min_mb} MB —— 已补足 {need / 1048576:.1f} MB（追加 _padding.bin，"
         f"导入时会被忽略）")
    return need


def _manifest_note(edition: str) -> str:
    """manifest 里那句"包里有什么、没什么" —— 两版措辞不同，别让人按完整版的说明找东西。"""
    if edition == "lite":
        # 名单只维护一份：这里直接从 RESHADE_DEPS 生成，别再手抄一遍（抄漏了说明就会骗人）。
        skipped = " / ".join(RESHADE_DEPS)
        return ("轻量版离线依赖包（应急用，不随 Release 发布）。包含服装 Mod 与乳摇要用的可再分发"
                "组件原件（XXMI / XXMI-Libs / EFMI / EFF / Endfield Poser）与随包资产段"
                f"（assets/，含 EFMI RabbitFX）；**不含**任何 ReShade 链路的东西（{skipped}，"
                "以及 assets 里的 nvngx / dlss5 / addon）；VC++ 运行库不在包内"
                "（微软条款：必须跑官方安装器）。")
    return ("离线依赖包（应急用，不随 Release 发布）。包含可再分发的全部组件原件"
            "（XXMI / XXMI-Libs / EFMI / EFF / ReShade / DLSS5-Feeder / iMMERSE / "
            "Endfield Poser / Streamline）与随包资产段（assets/，含 EFMI "
            "RabbitFX）；VC++ 运行库不在包内（微软条款：必须跑官方安装器）。")


def is_reshade_asset(relative: Path) -> bool:
    """这个（相对仓库根的）资产是否属于 ReShade 资产组（轻量版不收）。

    与 `build_assets_bundle.py` 的同名函数是**同一套判据**（那里决定 assets-bundle 收什么，
    这里决定离线包的 assets 段收什么）。两份是刻意各写一份的：这两个脚本互相独立，谁都不
    import 谁（同 `_resolve_modtest_dir` 的先例）。
    """
    parts = relative.parts
    return len(parts) >= 2 and parts[0] == "assets" and parts[1] in RESHADE_ASSET_GROUPS


def build(out: Path, *, download: bool = True, min_mb: int = 0,
          sync_modtest: bool = True, edition: str = "full") -> int:
    with tempfile.TemporaryDirectory(prefix="mc-deps-") as tmp:
        work = Path(tmp)
        entries = collect(work / "deps", download=download, edition=edition)
        if not entries:
            _log("!! 一个组件都没收到（检查网络或本机缓存/旧离线包）")
            return 1
        required = ["XXMI", "XXMI-Libs", "EFMI", "EFF", "Poser", "Streamline", "SecondaryMotion"]
        if edition == "full":
            required += list(RESHADE_DEPS)
        missing = [key for key in required if key not in entries]
        if missing:
            _log("!! 离线包缺组件：" + "、".join(missing))
            _log("   （不会覆盖旧离线包；请联网重试，或先把原件放进缓存/旧离线包）")
            return 1
        manifest = {
            "format": offline_deps_format(),
            "kind": "deps-bundle",
            "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            # ⚠️ 2026-10-18 更正：这段文案原来写「Poser / Streamline / VC++ 不在包内（许可原因）」，
            # 而 2026-10-12 逐一查许可证原文后 Poser（AGPL-3.0）与 Streamline（MIT）**本来就允许
            # 再分发**，包里一直带着它们 ⇒ 说明与实际自相矛盾（用户看说明会以为没带）。
            # 现在只写真正进不了包的：VC++（微软条款，必须跑官方安装器）。
            "note": _manifest_note(edition),
            # 两版各打各的包（名字不同），manifest 里也写明形态 —— 导入侧据此一眼分辨。
            "edition": edition,
            "deps": entries,
        }
        (work / MANIFEST_NAME).write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
        (work / README_NAME).write_text(_readme(entries, edition), encoding="utf-8")

        # 许可全文（再分发的前提）：AGPL-3.0（Poser）与 MIT（Streamline）都从各自仓库取，
        # 走 API（网页被加速器劫持时 API 仍然通）。取不到就退化成"指向仓库 URL"的说明，
        # **不因此中断打包**（但不能悄悄漏掉 —— 说明里会写清）。
        licenses = work / "licenses"
        licenses.mkdir(parents=True, exist_ok=True)
        (licenses / "AGPL-3.0.txt").write_text(
            _license_text(runtime_deps.POSER_REPO), encoding="utf-8")
        (licenses / "EFF-AGPL-3.0.txt").write_text(
            _license_text(runtime_deps.EFF_REPO), encoding="utf-8")
        # 两个形态都收 Streamline（见 RESHADE_DEPS 的说明）⇒ 许可也两份都放。
        (licenses / "Streamline-MIT.txt").write_text(
            _license_text("NVIDIA-RTX/Streamline"), encoding="utf-8")

        out.parent.mkdir(parents=True, exist_ok=True)
        count = 0
        total = 0
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.write(work / MANIFEST_NAME, MANIFEST_NAME)
            archive.write(work / README_NAME, README_NAME)
            for item in sorted(licenses.iterdir()):
                if item.is_file():
                    archive.write(item, f"licenses/{item.name}")
            for item in sorted((work / "deps").iterdir()):
                if item.is_file():
                    archive.write(item, f"deps/{item.name}")
                    count += 1
                    total += item.stat().st_size
            if ASSETS.is_dir():
                for item in sorted(ASSETS.rglob("*")):
                    if not item.is_file():
                        continue
                    # 轻量版把 ReShade 资产组（nvngx / dlss5 / addon）整组排除，其余照旧。
                    if edition != "full" and is_reshade_asset(item.relative_to(ROOT)):
                        continue
                    archive.write(item, str(item.relative_to(ROOT)).replace("\\", "/"))
                    count += 1
                    total += item.stat().st_size
            else:
                _log("!! 本机没有 assets\\ 目录 —— 包里不含随包资产（DLSS 运行库等）")
    _pad_to_min_size(out, min_mb)
    digest = sha256_of(out)
    (out.with_name(out.name + ".sha256")).write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    _log(f"完成：{out}")
    _log(f"      {count} 个文件 / 原始 {total / 1048576:.1f} MB / 包体 {out.stat().st_size / 1048576:.1f} MB")
    _log(f"      sha256 {digest}")
    _log("分发：**不进 Release**，只作无法访问 GitHub 时的应急搬运（QQ 群）。")
    if sync_modtest:
        # 用户 2026-10-14：「**以后离线包也放 modtest**」—— 在 modtest 里测"离线导入"时
        # 手边就有这一份，不必再从 dist 手动拷。加 `--skip-modtest` 可关掉。
        sync_to_modtest(out)
    return 0


def _resolve_modtest_dir() -> Path:
    """测试目录：默认 `<父目录>\\modtest`；也认 `<工作区名>-modtest`。

    ⚠️ 与 `scripts/build_release.py` 的 `_resolve_modtest_dir()` **同一套约定**
    （用户 2026-10-09：「以后 D:\\emc-modtest 等效于那边的 modtest」）。
    两处各写一份是**刻意**的：这两个脚本互相独立，谁都不该 import 另一个。
    """
    sibling = ROOT.parent / f"{ROOT.name}-modtest"
    if sibling.is_dir():
        return sibling
    return ROOT.parent / "modtest"


def sync_to_modtest(bundle: Path) -> dict:
    """把离线包复制一份进测试目录（用户 2026-10-14：「**以后离线包也放 modtest**」）。

    与 `build_release.py` 同步 exe 是同一套做法：**只动这一份包**（先删同名旧包，再逐字节
    核对 sha256）；测试目录里的其它东西一概不碰；目录不存在就跳过并说明（不新建）。
    """
    dest_dir = _resolve_modtest_dir()
    if not dest_dir.is_dir():
        _log(f"测试目录不存在，跳过同步：{dest_dir}")
        return {"ok": False, "reason": "no-modtest", "dest": str(dest_dir)}
    dest = dest_dir / bundle.name
    try:
        if dest.is_file():
            dest.unlink()
        shutil.copy2(bundle, dest)
        # 校验和文件也一起带过去（离线和群里分发的第一步就是核对它）
        sums = bundle.with_name(bundle.name + ".sha256")
        if sums.is_file():
            shutil.copy2(sums, dest_dir / sums.name)
    except OSError as exc:  # noqa: BLE001
        _log(f"!! 同步进测试目录失败：{exc}")
        return {"ok": False, "reason": str(exc), "dest": str(dest)}
    match = sha256_of(dest) == sha256_of(bundle)
    _log(f"已放入测试目录：{dest}")
    _log(f"      {dest.stat().st_size / 1048576:.1f} MB，与 dist 核对"
         f"{'一致' if match else '**不一致**'}")
    return {"ok": match, "dest": str(dest), "match": match}


def offline_deps_format() -> int:
    from endfieldmodcontroller import offline_deps

    return offline_deps.BUNDLE_FORMAT


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="构建离线依赖包（应急用，不进 Release）")
    parser.add_argument("--edition", choices=EDITIONS, default="full",
                        help="full = 完整版（默认）；lite = 轻量版，不含任何 ReShade 链路组件与资产组")
    parser.add_argument("--out", default="", help="输出路径（缺省 dist\\<按 --edition 定名>）")
    parser.add_argument("--min-size-mb", type=int, default=None,
                        help=f"包体下限（不足就补足；缺省 完整版 {DEFAULT_MIN_SIZE_MB} MB、"
                             f"轻量版 0 = 不补；显式写 0 也不补）")
    parser.add_argument("--skip-modtest", action="store_true",
                        help="不同步进测试目录（默认会放一份到 modtest）")
    parser.add_argument("--all-editions", action="store_true",
                        help="两版一起打（deps-bundle.zip + deps-bundle-lite.zip）——"
                             "发版/群发默认就该两个都有")
    # 先把 stdout/stderr 切成 UTF-8 **再**解析参数：否则 `--help` 里的中文在 GBK 控制台上
    # 直接抛 UnicodeEncodeError（与 `build_assets_bundle.py` 同一处理）。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass
    args = parser.parse_args(argv)
    if shutil.which("git") is None:
        _log("提示：本脚本不需要 git，这里只是提醒你确认网络能访问 GitHub。")
    # 包名按形态定（完整版沿用历史名 `deps-bundle.zip`）。`--out` 显式给了就用它。
    out = Path(args.out) if args.out else DIST / BUNDLE_NAMES[args.edition]
    # 325 MB 那个下限是给**群里发完整版**定的；轻量版本来就小，补到 325 MB 反而难传 ⇒ 缺省不补。
    def _min_mb(edition: str) -> int:
        if args.min_size_mb is not None:
            return int(args.min_size_mb)
        return DEFAULT_MIN_SIZE_MB if edition == "full" else 0

    if args.all_editions:
        # 2026-11-28 用户：「现在应该要构建两个离线包」⇒ 一条命令打齐两个形态
        if args.out:
            raise SystemExit("!! --all-editions 不能和 --out 同时用（两个包路径不同）")
        rc = 0
        for edition in EDITIONS:
            _log(f"===== 打离线包：{edition} → {BUNDLE_NAMES[edition]} =====")
            rc = build(DIST / BUNDLE_NAMES[edition], download=True,
                       min_mb=_min_mb(edition), sync_modtest=not args.skip_modtest,
                       edition=edition) or rc
        return rc

    return build(out, download=True, min_mb=_min_mb(args.edition),
                 sync_modtest=not args.skip_modtest, edition=args.edition)


if __name__ == "__main__":
    raise SystemExit(main())
