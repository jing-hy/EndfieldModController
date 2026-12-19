# SPDX-License-Identifier: AGPL-3.0-only
"""资产选型与"装不装"的结论（**不碰 IO，可单测**）。

这几条以前散在四个安装器里，重复且容易改错一处：
* 离线包优先还是查上游 —— 一条判据，四个组件共用；
* 包里哪几个成员是要的 —— "先 `bin\\x64`、再兜底扁平包"，别在安装器里各写一份。

⚠️ 本模块只用 `config` 与自己声明的端口。
"""
from __future__ import annotations

import re
import time

from ...builtin import constants as _kd
from ...config import AppConfig

from . import ports as _ports


def version_tuple(value: str) -> tuple[int, ...]:
    """纯数字版本元组（用于离线包防降级比较，不引入外部模块）。"""
    parts = re.findall(r"\d+", str(value or ""))
    return tuple(int(p) for p in parts[:6]) if parts else ()


def is_offline_downgrade(
    ports: _ports.Ports,
    config: AppConfig,
    key: str,
    current: str,
    candidate: str,
) -> bool:
    """离线包版本严格低于已装版本时，避免静默降级覆盖本地新版。"""
    cur_t = version_tuple(current)
    cand_t = version_tuple(candidate)
    if not cur_t or not cand_t:
        return False
    if ports.offline.resolve_offline(config, key) is None:
        return False
    return cur_t > cand_t


def resolve_builtin_asset(
    ports: _ports.Ports,
    config: AppConfig,
    key: str,
    repo: str,
    pattern: str,
    *,
    include_prerelease: bool = False,
) -> tuple[str, str, str, str]:
    """**离线优先**地解析某个内置组件的安装包（2026-10-12 加）。

    用户 2026-10-12：「导入依赖包……这个适用于**连不上 github** 的」。离线包导入后
    `runtime\\_offline\\` 里就有原始安装包，这里先用它 —— 连 Release 查询都不用发
    （连不上 GitHub 的机器连网页查询都会超时）。返回值与 `latest_release_asset` 同构：
    `(来源, 版本, 资产名, sha256)`，其中来源可能是**本地文件路径**（`install_archive`
    认得这种形式，会跳过下载直接解压）。
    """
    offline = ports.offline.resolve_offline(config, key)
    if offline is not None:
        source, version, asset_name, digest = offline
        ports.launcher.note(config, f"{key}：使用离线依赖包里的 {asset_name}（不联网）")
        return (source, version, asset_name, digest)
    # ⚠️⚠️ **这下面就是「更新依赖最开始那几十秒」**（2026-11-07 实测 41 秒）：查上游 release
    # 走的是网页路线 + 自动换镜像线路，直连被掐时每筛一条线路都要探测，而**原来这里一行日志都没有**
    # ⇒ 用户看到的是"点了没反应、界面一动不动"。现在先报"开始"，超过 2 秒再报实际用时。
    started = time.time()
    ports.launcher.note(config, f"{key}：正在读取上游最新版本…（网络慢时会停在这一步）")
    try:
        return ports.upstream.latest_release_asset(
            repo, pattern, include_prerelease=include_prerelease)
    finally:
        elapsed = time.time() - started
        if elapsed >= 2.0:
            ports.launcher.note(config, f"{key}：查最新版本用了 {elapsed:.1f}s")


def xxmi_libs_zip(ports: _ports.Ports, release: dict) -> tuple[str, str, str]:
    """从 release 里挑 XXMI-Libs 的 zip：(资产名, 下载地址, digest)。

    XXMI-Libs 的资产**不是** `latest_release_asset` 那种"唯一匹配"：它同时发
    `Manifest.json`，所以这里按名字挑、再单独取清单。
    """
    assets = {str(asset.get("name") or ""): asset for asset in (release.get("assets") or [])}
    zip_name = next((name for name in assets
                     if _kd.XXMI_LIBS_ASSET_PATTERN.lower() in name.lower()), "")
    if not zip_name:
        raise RuntimeError(f"{_kd.XXMI_LIBS_REPO}: no asset matched {_kd.XXMI_LIBS_ASSET_PATTERN!r}")
    url = ports.upstream.asset_url(release, zip_name)
    digest = str((assets.get(zip_name) or {}).get("digest") or "")
    return zip_name, url, digest


def manifest_asset(ports: _ports.Ports, release: dict) -> tuple[str, str]:
    """XXMI-Libs 还要上游那份 `Manifest.json`：(下载地址, digest)。"""
    assets = {str(asset.get("name") or ""): asset for asset in (release.get("assets") or [])}
    return (ports.upstream.asset_url(release, _kd.XXMI_LIBS_MANIFEST),
            str((assets.get(_kd.XXMI_LIBS_MANIFEST) or {}).get("digest") or ""))


def streamline_members(ports: _ports.Ports, staging: object,
                       wanted: tuple[str, ...]) -> list:
    """从解压出来的暂存树里挑运行库：**先认 `bin\\x64`，再兜底扁平包**。

    ★ 兜底的是离线包那种**扁平结构**（只有 9 个 dll、没有 `bin\\x64` 层级）。
      判据没有放松 —— 仍然只认 `STREAMLINE_WANTED` 里那 9 个文件名。
    """
    picked = ports.archives.pick_members(staging, wanted, parent="x64")
    if picked:
        return picked
    return ports.archives.pick_members(staging, wanted)
