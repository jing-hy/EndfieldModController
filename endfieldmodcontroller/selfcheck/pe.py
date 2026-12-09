# SPDX-License-Identifier: AGPL-3.0-only
"""PE 探测（接口层）：**看导入表里有没有某个函数名**，不加载、不执行。

为什么需要它：面板按键链路的前提是「EFMI 的 `d3d11.dll` 必须导入 `GetAsyncKeyState`」
（见 `reshade_addon/src/vkey_inject.h`）。这条判据只能从 PE 结构里读，
所以放在接口层——领域层说的是"这条链路行不行"，怎么读由这里负责。
"""
from __future__ import annotations

from pathlib import Path


def imports_name_bytes(data: bytes, name: str) -> bool | None:
    """PE 字节流的**导入表**里有没有某个函数名（True / False / None = 不是 PE）。"""
    if len(data) < 0x40 or data[0:2] != b"MZ":
        return None
    e_lfanew = int.from_bytes(data[0x3C:0x40], "little")
    if e_lfanew <= 0 or e_lfanew + 24 > len(data) or data[e_lfanew:e_lfanew + 4] != b"PE\0\0":
        return None
    coff = e_lfanew + 4
    n_sections = int.from_bytes(data[coff + 2:coff + 4], "little")
    opt_size = int.from_bytes(data[coff + 16:coff + 18], "little")
    opt = coff + 20
    if opt + 2 > len(data):
        return None
    magic = int.from_bytes(data[opt:opt + 2], "little")
    is64 = magic == 0x20B
    dd = opt + (112 if is64 else 96)
    if dd + 16 > len(data):
        return None
    imp_rva = int.from_bytes(data[dd + 8:dd + 12], "little")   # 数据目录 1 = 导入表
    if imp_rva == 0:
        return False

    sections: list[tuple[int, int, int]] = []
    sec_off = opt + opt_size
    for index in range(n_sections):
        base = sec_off + index * 40
        if base + 40 > len(data):
            break
        vsize = int.from_bytes(data[base + 8:base + 12], "little")
        va = int.from_bytes(data[base + 12:base + 16], "little")
        raw_size = int.from_bytes(data[base + 16:base + 20], "little")
        raw_ptr = int.from_bytes(data[base + 20:base + 24], "little")
        sections.append((va, max(vsize, raw_size), raw_ptr))

    def to_offset(rva: int) -> int | None:
        for va, size, raw in sections:
            if va <= rva < va + size:
                return raw + (rva - va)
        return None

    table_off = to_offset(imp_rva)
    if table_off is None:
        return None
    target = name.encode("ascii").lower()
    step = 8 if is64 else 4
    # ⚠ `IMAGE_THUNK_DATA.u1.AddressOfData` 是**完整的**指针宽度值（RVA），
    #   别再按"前 4 字节"去截（2026-10-02 自测里踩过：加偏移会让每个名字都读飞）。
    ordinal_flag = 1 << (63 if is64 else 31)
    mask = ordinal_flag - 1

    off = table_off
    for _ in range(4096):                      # 导入描述符数组，以全 0 项结尾
        if off + 20 > len(data) or data[off:off + 20] == b"\0" * 20:
            break
        first_thunk = int.from_bytes(data[off + 16:off + 20], "little")
        lookup = int.from_bytes(data[off:off + 4], "little") or first_thunk
        thunk_off = to_offset(lookup)
        if thunk_off is not None:
            for index in range(8192):
                pos = thunk_off + index * step
                if pos + step > len(data):
                    break
                value = int.from_bytes(data[pos:pos + step], "little")
                if value == 0:
                    break
                if value & ordinal_flag:
                    continue
                name_off = to_offset(value & mask)
                if name_off is None or name_off + 2 > len(data):
                    continue
                end = data.find(b"\0", name_off + 2)
                if end < 0:
                    continue
                if data[name_off + 2:end].lower() == target:
                    return True
        off += 20
    return False


def imports_name(path: Path, name: str) -> bool | None:
    """PE 文件的导入表里有没有某个函数名（None = 读不了或不是 PE）。

    只读文件头 + 导入表，不加载、不执行 —— 用来回答"这个 dll 靠什么读键"这类事实问题
    （面板能不能生效就取决于 EFMI 的 d3d11.dll 里有没有 `GetAsyncKeyState` 这个入口，
    见 `reshade_addon/src/vkey_inject.h`）。
    """
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    return imports_name_bytes(data, name)
