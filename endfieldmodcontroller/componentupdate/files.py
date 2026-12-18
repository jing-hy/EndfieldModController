# SPDX-License-Identifier: AGPL-3.0-only
"""文件与本地版本的**动手侧**（接口层：怎么动手）。

两件事：
* **先备份、后原子替换**（`write_bytes_with_backup`）—— 更新组件时旧文件一律留一份
  `*.bak-<时间戳>`；
* **本地已装版本**的读取（各组件的 marker / `version.txt` / 文件名 / XXMI 配置里的
  `deployed_version`）—— 判"有没有新版"要用它，但读法属于接口层。
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .. import deviceinfo, fsutil, rabbitfx, reshade_integration, runtime_assets, runtime_deps
from ..config import AppConfig
from ..messages import msg
from . import pe as _pe


def file_version(path: Path) -> str:
    """PE 文件版本资源（唯一一份实现在 `pe.py`，这里只做转发入口）。"""
    return _pe.file_version(path)


# ── 只读的「它在不在 / 多大 / 目录里有什么 / 内容是什么」 ────────────────
# 用例层判「有没有新版」要看这些东西，但**怎么读**属于这一层：
# 判断留在领域，动手的写法只在这里有一份。


def is_file(path: Path) -> bool:
    """这个路径是个文件吗。"""
    return Path(path).is_file()


def is_dir(path: Path) -> bool:
    """这个路径是个目录吗。"""
    return Path(path).is_dir()


def stat_size(path: Path) -> int:
    """文件大小；读不到（不存在 / 无权限）就是 0。"""
    try:
        return Path(path).stat().st_size
    except OSError:
        return 0


def glob(directory: Path, pattern: str) -> list[Path]:
    """目录里按通配符列出的条目（目录不存在 ⇒ 空列表，不抛）。"""
    try:
        return sorted(Path(directory).glob(pattern))
    except OSError:
        return []


def read_bytes(path: Path) -> bytes:
    """整个文件的字节（老安装器走 7z 兜底时要再读一次解出来的文件）。"""
    return Path(path).read_bytes()


def stamp() -> str:
    """备份文件名里的时间戳（`YYYYmmdd-HHMMSS`）。"""
    import time

    return time.strftime("%Y%m%d-%H%M%S")


@contextmanager
def temporary(prefix: str) -> Iterator[Path]:
    """临时目录（下载 / 解包都在这里做，校验通过才替换目标）。"""
    with tempfile.TemporaryDirectory(prefix=prefix) as path:
        yield Path(path)


def write_bytes_with_backup(target: Path, data: bytes) -> None:
    """写文件：目标已存在就**先备份**成 `*.bak-<时间戳>`，再原子替换。"""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file():
        shutil.copy2(target, fsutil.unique_sibling(target.with_name(f"{target.name}.bak-{stamp()}")))
    fsutil.write_bytes_atomic(target, data)


def read_json(path: Path) -> dict[str, Any]:
    """读 JSON（读不到 / 坏了都返回空字典，不让判断本身变成故障）。"""
    path = Path(path)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def version_from_filename(directory: Path, prefix: str) -> str:
    """目录里 `<prefix>*` 文件名中的第一个版本号（`renodx-dlss5-1.2.3.addon64` ⇒ 1.2.3）。"""
    for item in Path(directory).glob(f"{prefix}*"):
        match = re.search(r"(\d+(?:\.\d+)+)", item.name)
        if match:
            return match.group(1)
    return ""


def sbm_local_version(config: AppConfig) -> str:
    """乳摇插件本地版本：优先读 `version.txt`，读不到才退回目录名。"""
    root = config.secondary_motion_root
    if root is None:
        return ""
    for base in (root, root / "SecondaryMotion"):
        version_file = base / "version.txt"
        if version_file.is_file():
            try:
                text = version_file.read_text(encoding="utf-8", errors="replace").strip().lstrip("vV")
            except OSError:
                text = ""
            if text:
                return text
    match = re.search(r"[vV](\d+(?:\.\d+)+)", root.name)
    return match.group(1) if match else ""


def poser_local_version(config: AppConfig) -> str:
    """Poser 安装包本地版本：读 `runtime_deps` 写的 marker（记录上游 tag）。"""
    marker = config.poser_path / runtime_deps.MARKER_NAME
    data = read_json(marker)
    return str(data.get("version") or "")


def eff_local_version(config: AppConfig) -> str:
    """EFF 安装包本地版本：读 `runtime_deps` 写的 marker（记录上游 tag）。"""
    marker = config.eff_path / runtime_deps.MARKER_NAME
    data = read_json(marker)
    return str(data.get("version") or "")


def rabbitfx_local_version(config: AppConfig) -> str:
    """本机 `_deps/RabbitFX` 的版本号（读不到返回空串 = 未知/未装）。"""
    return rabbitfx.local_version(config)


def rabbitfx_install_dir(config: AppConfig) -> Path:
    """本机 RabbitFX 的落点（`<Mod 库>/_deps/RabbitFX`）。"""
    return rabbitfx.install_dir(config)


def xxmi_versions(config: AppConfig) -> dict[str, Any]:
    """XXMI / EFMI 启动器配置里的 `Packages.*.deployed_version`（用户实际在用的那份）。"""
    launcher = config.xxmi_launcher_path
    result: dict[str, Any] = {"name": "XXMI / EFMI", "launcher": str(launcher or ""), "packages": {}}
    if launcher is None:
        return result
    config_path = reshade_integration.xxmi_config_path(launcher)
    if config_path is None:
        return result
    data = read_json(config_path)
    packages = (data.get("Packages") or {}).get("packages") or {}
    result["packages"] = {
        key: (value or {}).get("deployed_version", "") for key, value in packages.items()
    }
    return result


def dlssnr_variant_tag(config: AppConfig) -> str:
    """本机在用的 DLSS5 运行库变体 + 本机架构，形如 `official（RTX 50 系（sm_120））`。"""
    try:
        sm = deviceinfo.best_rtx_sm()
        marker = runtime_assets.read_dlssnr_marker(config)
        variant = str(marker.get("variant") or "") or deviceinfo.dlss5_runtime_variant(sm)
        return msg("component.dlssnr_variant_tag", variant=variant or "?",
                   label=deviceinfo._sm_label(sm) if sm else msg("component.sm_unsupported"))
    except Exception:  # noqa: BLE001 - 读不到就不显示，不能因此让更新检查整项失败
        return ""


def builtin_local_version(config: AppConfig, key: str) -> str:
    """读内置组件（XXMI / XXMI-Libs / EFMI）**本地已装版本**。

    ⚠️ 三者必须各读**自己的 marker**、取 `version` 键（2026-10-16 修的两处真实缺陷：
    以前一律指向 XXMI 根、又读 `XXMI-Libs_version` ⇒ 恒为空串 ⇒ 永远不说有新版）。
    另外三者都跟随**用户指向的那份 XXMI**（他指定了外部 XXMI 时，"本地版本"必须是那一份的）。
    """
    try:
        xxmi_root, external = runtime_deps.xxmi_target_root(config)
        roots = {
            "XXMI": xxmi_root,
            "XXMI-Libs": xxmi_root / "Resources" / "Packages" / "XXMI",
            "EFMI": runtime_deps.efmi_target_root(config, xxmi_root, external=external),
        }
        root = roots.get(key)
        if root is None:
            return ""
        marker = runtime_deps._read_marker(root) or {}
        return str(marker.get("version") or "")
    except Exception:  # noqa: BLE001
        return ""
