# SPDX-License-Identifier: AGPL-3.0-only
"""zip 资产包：安全解包（防目录穿越）与**逐条分卷校验**（只读，不落地）。

两个判据都只在"动手"这一侧：解包只接受 `assets/...` 下的条目、拒绝 `..`；
校验只核对"清单列出的每个文件/每一卷到底在不在包里"。**要不要导入**由用例层决定。
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path
from typing import Any

from .constants import CHUNK, MANIFEST_NAME


def member_names(path: Path) -> list[str]:
    """zip 里的成员名（去掉目录条目）。打不开会抛 `BadZipFile` / `OSError`，由调用方处理。"""
    with zipfile.ZipFile(path) as archive:
        return [name for name in archive.namelist() if not name.endswith("/")]


def extract_bundle(archive: Path, dest_root: Path) -> int:
    """只接受压缩包里 `assets/...` 下的条目（防目录穿越 / 防乱写）。"""
    written = 0
    with zipfile.ZipFile(archive) as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
            if "assets" not in parts or ".." in parts:
                continue
            relative = parts[parts.index("assets"):]
            target = Path(dest_root).joinpath(*relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(name))
            written += 1
    return written


def copy_member(archive_path: Path, member: str, dest: Path) -> None:
    """把 zip 里某个成员**分块**写到 dest（大文件不整份进内存）。"""
    with zipfile.ZipFile(archive_path) as archive, archive.open(member) as source:
        with open(dest, "wb") as sink:
            shutil.copyfileobj(source, sink, CHUNK)


def inspect_assets_zip(archive_zip: Any, names: list[str]) -> dict[str, Any]:
    """**逐条校验**一个"依赖的随包 zip"够不够用（只读，不落地）。

    ⚠️ 为什么不能只看"有没有 `assets/` 目录"（用户 2026-10-05：「**而且也要检查**」）：
    打包/搬运/网盘转存时丢一个分卷是常事，而缺卷的后果是"导入看起来成功、之后解压报错"，
    用户完全不知道哪里不对。同类教训：构造离线素材时**只看文件数/总体积一定会翻车**，
    必须逐条核对关键条目。

    判据（对 zip 里每个 `assets/<组>/manifest.json`）：
      * manifest 要能解析、要有文件清单；
      * 它列出的每个文件，**要么** `assets/<组>/<文件名>`（未压缩形态）在包里，
        **要么**它声明的**全部分卷**都在包里 —— 少一卷就算不完整。
    """
    normalized = {str(name).replace("\\", "/") for name in names}
    groups: dict[str, str] = {}          # 组名 → manifest 在 zip 里的路径
    for name in normalized:
        parts = [part for part in name.split("/") if part not in ("", ".")]
        if len(parts) >= 3 and parts[0] == "assets" and parts[-1] == MANIFEST_NAME:
            groups[parts[1]] = name
    if not groups:
        return {"kind": "", "ok": False, "groups": [], "problems": []}

    problems: list[str] = []
    for group in sorted(groups):
        manifest_name = groups[group]
        try:
            data = json.loads(archive_zip.read(manifest_name).decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{group}/manifest.json 读不出来（{exc}）")
            continue
        entries = (data or {}).get("files") if isinstance(data, dict) else None
        if not isinstance(entries, dict) or not entries:
            problems.append(f"{group}/manifest.json 里没有文件清单")
            continue
        for file_name, entry in entries.items():
            if not isinstance(entry, dict):
                continue
            if f"assets/{group}/{file_name}" in normalized:
                continue                  # 未压缩形态直接给出来了，算数
            parts = [str(item) for item in (entry.get("parts") or [])]
            if not parts:
                problems.append(f"{group}：{file_name} 既没有分卷记录、包里也没有这个文件")
                continue
            missing = [item for item in parts if f"assets/{group}/{item}" not in normalized]
            if missing:
                problems.append(f"{group}：{file_name} 缺分卷 {'、'.join(missing)}")
    return {
        "kind": "bundle",
        "ok": not problems,
        "groups": sorted(groups),
        "problems": problems,
    }
