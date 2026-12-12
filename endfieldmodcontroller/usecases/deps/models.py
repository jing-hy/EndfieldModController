# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单的**数据模型**（纯数据：字段 + 解析，无 IO）。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from . import ports as _ports


@dataclass
class DependencySpec:
    key: str
    display: str
    source: str
    install_dir: str
    version: str = ""
    enabled: bool = True
    gamebanana_id: int | None = None
    file_name_contains: str = ""
    repo: str = ""
    asset_pattern: str = ""
    url: str = ""
    extract: bool = True
    strip_root: bool = True
    required_file: str = ""
    notes: str = ""

    @classmethod
    def from_dict(cls, key: str, data: dict[str, Any]) -> "DependencySpec":
        return cls(
            key=key,
            display=str(data.get("display") or key),
            source=str(data.get("source") or ""),
            install_dir=str(data.get("install_dir") or f"_deps/{key}"),
            version=str(data.get("version") or ""),
            enabled=bool(data.get("enabled", True)),
            gamebanana_id=int(data["gamebanana_id"]) if data.get("gamebanana_id") else None,
            file_name_contains=str(data.get("file_name_contains") or ""),
            repo=str(data.get("repo") or ""),
            asset_pattern=str(data.get("asset_pattern") or ""),
            url=str(data.get("url") or ""),
            extract=bool(data.get("extract", True)),
            strip_root=bool(data.get("strip_root", True)),
            required_file=str(data.get("required_file") or ""),
            notes=str(data.get("notes") or ""),
        )


@dataclass
class UpdateResult:
    key: str
    status: str                 # up_to_date | updated | downloaded | missing | error | skipped
    message: str = ""
    version: str = ""
    path: str = ""


def load_manifest(ports: _ports.Ports, path: Any) -> dict[str, DependencySpec]:
    """读清单并把每一条转成 `DependencySpec`（坏一条跳过，不影响其它条）。"""
    raw = ports.files.read_manifest_json(path)
    out: dict[str, DependencySpec] = {}
    for key, value in raw.items():
        if isinstance(value, dict):
            try:
                out[key] = DependencySpec.from_dict(key, value)
            except (TypeError, ValueError):
                continue
    return out
