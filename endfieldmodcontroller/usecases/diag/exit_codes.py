# SPDX-License-Identifier: AGPL-3.0-only
"""退出码 → 人话（纯判定，不碰任何外部状态）。

为什么需要（2026-10-04 加）：反馈者机器上抓到 `exit_code=3221225781`，而当时包里
**只有裸数字** —— 事后得靠人工把它折成 `0xC0000135` 再去查表，才知道是
`STATUS_DLL_NOT_FOUND`。这个码本身是最强的判据之一（"有 DLL 没加载起来"），
必须一抓下来就写成能直接读的形态。
取值：Windows NTSTATUS 常量（ntstatus.h）+ 常见 CRT/运行时退出码。
"""
from __future__ import annotations

import re
from typing import Any

from ...messages import msg

EXIT_CODE_NAMES: dict[int, tuple[str, str]] = {
    0xC0000005: ("STATUS_ACCESS_VIOLATION", "访问了非法内存 —— 典型的内存/兼容性问题"),
    0xC0000017: ("STATUS_NO_MEMORY", "内存不足"),
    0xC000001D: ("STATUS_ILLEGAL_INSTRUCTION",
                 "执行了非法指令（CPU 指令集不匹配，或注入器写坏了指令流）"),
    0xC0000022: ("STATUS_ACCESS_DENIED", "权限被拒绝"),
    0xC000007B: ("STATUS_INVALID_IMAGE_FORMAT", "32/64 位混用或映像损坏"),
    0xC0000094: ("STATUS_INTEGER_DIVIDE_BY_ZERO", "整数除零"),
    0xC0000096: ("STATUS_PRIVILEGED_INSTRUCTION", "执行了特权指令"),
    0xC00000FD: ("STATUS_STACK_OVERFLOW", "栈溢出"),
    0xC000013A: ("STATUS_CONTROL_C_EXIT",
                 "进程被结束（Ctrl+C / 被别的程序 TerminateProcess）—— **不是自己崩的**"),
    0xC0000135: ("STATUS_DLL_NOT_FOUND",
                 "**有 DLL 加载失败** —— 被杀毒隔离 / 缺 VC 运行库 / 注入的 proxy 没有转发成功"),
    0xC0000139: ("STATUS_ENTRYPOINT_NOT_FOUND",
                 "DLL 里找不到入口点 —— 典型的**版本不匹配**（放错了另一版的 dll）"),
    0xC0000142: ("STATUS_DLL_INIT_FAILED", "DLL 找到了、但初始化失败"),
    0xC0000374: ("STATUS_HEAP_CORRUPTION", "堆被写坏"),
    0xC0000409: ("STATUS_STACK_BUFFER_OVERRUN",
                 "栈保护触发（/GS），或 **CRT 的 fail-fast**：C++ 异常逃出 DllMain / "
                 "std::terminate() 也走这里 —— 现场常常是游戏里弹一个"
                 "「Microsoft Visual C++ Runtime Library / Runtime Error!」对话框"),
    0xC0000417: ("STATUS_INVALID_CRUNTIME_PARAMETER", "传给 CRT 的参数非法"),
    0xC0000602: ("STATUS_FAIL_FAST_EXCEPTION", "主动 fail-fast（断言/完整性检查没过）"),
    0x40000015: ("FATAL_APP_EXIT",
                 "CRT 致命退出（abort() 被调用 —— 同样会弹 Runtime Error 对话框）"),
}


def describe_exit_code(code: Any) -> str:
    """把退出码写成人能读的一行；**认不出就如实说认不出，不猜**。

    退出码在 Windows 上是 32 位无符号，但 `ctypes` 有时给回带符号整数 —— 这里统一
    折成无符号再查表（否则 `0xC0000135` 会显示成 `-1073741515`，没人认得出）。
    """
    if code is None:
        return msg("diag.exit_code.no_code")
    try:
        value = int(code)
    except (TypeError, ValueError):
        return msg("diag.exit_code.not_int", code=code)
    unsigned = value & 0xFFFFFFFF
    if unsigned == 0:
        return msg("diag.exit_code.ok")
    text = f"0x{unsigned:08X}（{unsigned}）"
    known = EXIT_CODE_NAMES.get(unsigned)
    if known:
        return f"{text} {known[0]} —— {known[1]}"
    if unsigned <= 0xFF:
        return msg("diag.exit_code.plain", text=text)
    return msg("diag.exit_code.unknown", text=text)


def describe_reason(reason: str) -> str:
    """给 `exit_code=…` 这类内部 reason 补上人能读的解释。

    ⚠️ 只用于写进诊断包（`note`），**绝不参与 `is_normal_exit_reason` 的判据** ——
    那个函数按精确字符串比对（`exit_code=0`），改格式会把判据弄坏。
    """
    text = str(reason or "").strip()
    match = re.fullmatch(r"exit_code=(-?\d+)", text)
    if not match:
        return text
    return f"{text} → {describe_exit_code(int(match.group(1)))}"


def is_normal_exit_reason(reason: str) -> bool:
    """这次退出算"正常"吗（只有 `exit_code=0` 才算；超时/进程消失一律按异常处理）。

    为什么不看 Player.log 的卸载统计：那个判据属于"崩溃归因"（崩溃域），
    而这里只是决定**要不要打一个几十 MB 的包**——保守一点，只认明确的退出码 0。
    """
    return str(reason or "").strip() in ("exit_code=0", "exit_code=None")
