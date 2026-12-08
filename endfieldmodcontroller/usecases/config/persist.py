# SPDX-License-Identifier: AGPL-3.0-only
"""配置的保存语义：原子写 + 「写不进去也不许让程序起不来」。

两条都是事故换来的（2026-10-03 用户实测 `[WinError 2] config.json.tmp-10116 -> config.json` ——
杀软实时扫描把刚写出的临时文件吃掉；以及「配置目录只读（程序装在 Program Files）」这种机器）：

* **写必须原子**：半截 JSON 会让下次启动解析失败 → 配置静默重置；
* **失败只记不抛**：配置目录只读不该让程序起不来 —— `safe_save` 返回 False，调用方继续跑。

2026-12-08 v2 重构 · 卡「配置与路径」：从 config.py 原样搬出。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def save(ports: Any, config: Any, path: Path | None = None) -> None:
    """保存配置（原子写），成功后清掉「有未落盘改动」标记。

    不传 path 时用 `_config_path`（由 `load()` 记住的那份）；都没有就 ValueError ——
    这个错误必须冒出来，否则「存了但不知道存到哪」会静默丢配置。
    """
    if path is None:
        if not config._config_path:
            raise ValueError(
                "AppConfig.save() called without a path and without a loaded config file. "
                "Pass an explicit path or use AppConfig.load() first."
            )
        path = Path(config._config_path)
    else:
        path = Path(path)
    config._config_path = str(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(config.to_dict(), ensure_ascii=False, indent=2)
    # **原子写 + 退避重试**：直接 write_text 覆盖时，写到一半被杀/断电会留下半截 JSON，
    # 下次启动解析失败 → 配置静默重置（「配置莫名清空」就是这么来的）。实现在
    # `fsutil.write_text_atomic`（唯一实现，activation 的清单、MC_Probe.ini、注入库写入
    # 同样走它）。
    ports.files.write_text_atomic(path, payload)
    # 落盘成功 ⇒ 磁盘与内存一致，清掉「未落盘」标记（见 `__setattr__`）
    object.__setattr__(config, "_has_unsaved_changes", False)


def safe_save(ports: Any, config: Any, path: Path) -> bool:
    """保存配置，失败只记不抛 —— 配置目录只读（如装在 Program Files）不该让程序起不来。"""
    try:
        save(ports, config, path)
        return True
    except (OSError, TypeError, ValueError):
        return False


def read_payload(ports: Any, path: Path) -> Any:
    """读并解析 config.json（编码容错）；解析失败仍抛 OSError/ValueError 给调用方隔离。"""
    return json.loads(ports.files.read_text(path))

