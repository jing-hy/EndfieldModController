# SPDX-License-Identifier: AGPL-3.0-only
"""探测文件**内置了哪些 CUDA 架构**（fatbin 记录）—— 判"这份运行库能不能在本机跑"。

判据与社区工具（DLSS5-Autopilot `core/gpu.py`）同源，只读魔数与 header，不做反汇编。
"哪份该给哪张卡"的**决策**不在本文件（见 `usecases/assets/dlssnr.py`）。
"""
from __future__ import annotations

import mmap
import struct
from pathlib import Path
from typing import Any

from .constants import _FATBIN_MAGIC, _KNOWN_SM


def dll_architectures(path: Path) -> set[int]:
    """读 DLL 里 **CUDA fatbin 记录**声明的架构集合（如 `{75, 86, 89, 120}`）。

    为什么不用 PE/ELF 头：内核 cubin 是压缩的，架构号写在 fatbin entry 的 header 里。
    做法与社区工具（DLSS5-Autopilot `core/gpu.py`）同源：扫 `0xBA55ED50` 魔数 →
    读 headerSize/fatSize → 逐个 entry 试偏移 24/28/20 上的 sm 字段。

    ⚠️ 这是**启发式识别**（不是反汇编），但对"这份文件能不能在本机跑"足够 ——
    它给出的正是我们要的判据，且与上游一致。用 mmap，只把真正读到的页换进来
    （文件有 165 MB，整份读进内存没必要）。
    """
    found: set[int] = set()
    try:
        with open(path, "rb") as handle:
            try:
                data: Any = mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)
            except (OSError, ValueError):
                data = handle.read()
            try:
                offset = 0
                while True:
                    hit = data.find(_FATBIN_MAGIC, offset)
                    if hit < 0:
                        break
                    offset = hit + 4
                    try:
                        header_size = struct.unpack_from("<H", data, hit + 6)[0]
                        fat_size = struct.unpack_from("<Q", data, hit + 8)[0]
                        if header_size < 16 or not (0 < fat_size <= len(data)):
                            continue
                        walk, end = hit + header_size, hit + header_size + fat_size
                        while walk < end - 32:
                            entry_header = struct.unpack_from("<I", data, walk + 4)[0]
                            payload = struct.unpack_from("<Q", data, walk + 8)[0]
                            if entry_header < 24 or entry_header > 4096 or not (0 < payload <= len(data)):
                                break
                            for shift in (24, 28, 20):
                                if walk + shift + 4 > len(data):
                                    continue
                                sm = struct.unpack_from("<I", data, walk + shift)[0]
                                if sm in _KNOWN_SM:
                                    found.add(sm)
                                    break
                            walk += entry_header + payload
                    except Exception:  # noqa: BLE001 - 启发式扫描，坏块跳过即可
                        continue
            finally:
                if hasattr(data, "close"):
                    data.close()
    except OSError:
        return set()
    return found
