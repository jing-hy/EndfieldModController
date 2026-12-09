# SPDX-License-Identifier: AGPL-3.0-only
"""XXMI 配置的脱敏副本，以及"另一份 XXMI"的定位。

§sanitized_xxmi_config§ 全在接口层的 §xxmi_config_path§ 之上：签名字段一律替换成长度。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ports import Ports


def sanitized_xxmi_config(ports: Ports, config: Any, launcher: Path | None = None) -> tuple[str, str]:
    """XXMI 的 §Config.json§ **脱敏副本**（签名值只留长度）。

    §launcher§ 省略时取 §config.xxmi_launcher_path§（当前生效的那份）；
    传进来则采**指定那一份**——用于 2026-12-03 补的「外部 XXMI 也采一份」缺口。

    为什么要塞整份：§xxmi_summary§ 只给几个字段，而"注入库到底列了什么、顺序如何、
    有没有多出别的库"全在原文里。签名字段是用户自己的 ECDSA 签名（私钥不在其中），
    但**没必要把它带走** —— 一律替换成 §<已省略，长度 N>§。
    """
    if launcher is None:
        launcher = config.xxmi_launcher_path
    if launcher is None:
        return "", "没有定位到 XXMI Launcher"
    path = ports.observe.xxmi_config_path(launcher)
    if not path or not ports.files.is_file(path):
        return "", f"XXMI 配置不存在: {path}"
    data = ports.files.read_json(path)
    if data is None:
        return "", f"读取 XXMI 配置失败: {path}"

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            out = {}
            for key, value in node.items():
                if isinstance(value, str) and ("signature" in key.lower() or "private" in key.lower()):
                    out[key] = f"<已省略，长度 {len(value)}>"
                else:
                    out[key] = _walk(value)
            return out
        if isinstance(node, list):
            return [_walk(item) for item in node]
        return node

    try:
        return json.dumps(_walk(data), ensure_ascii=False, indent=2), ""
    except (TypeError, ValueError) as exc:
        return "", f"序列化失败: {exc}"


def external_xxmi_launcher(ports: Ports, config: Any) -> Path | None:
    """§config.xxmi_launcher§ 字段指向的那份 XXMI（文件真在才算）。

    ★ 2026-12-03 补的缺口：§xxmi_launcher_path§ 在「使用内置 XXMI」开着时**只返回内置**，
    而现场出现过「界面开关开着、一键启动实际拉起的却是字段里那个外部 XXMI」——
    2026-12-03 的诊断包里 §launch.log§ 的 launch command 指向外部 §XXMI§ 目录，
    包里却只有内置那份的日志，于是「外部 XXMI 到底有没有注入」无从判断。
    """
    raw = str(getattr(config, "xxmi_launcher", "") or "").strip()
    if not raw:
        return None
    try:
        path = Path(config.resolve_path(raw))
    except Exception:  # noqa: BLE001
        return None
    return path if ports.files.is_file(path) else None
