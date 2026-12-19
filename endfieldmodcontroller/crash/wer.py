# SPDX-License-Identifier: AGPL-3.0-only
"""Windows WER 报告：读出故障模块与异常代码（崩溃最硬的一手材料）。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

from pathlib import Path

from . import constants as _constants



# ---------------------------------------------------------------------------
# WER 报告：Windows 自己写的崩溃记录（"故障模块 + 异常代码"最硬的一手材料）
# ---------------------------------------------------------------------------
def _wer_text(path: Path) -> str:
    """WER 报告是 UTF-16LE（带 BOM）；读不出来时退回 utf-8，别让编码问题吃掉证据。"""
    for encoding in ("utf-16", "utf-8"):
        try:
            return path.read_text(encoding=encoding, errors="replace")
        except (OSError, UnicodeError):
            continue
    return ""




def wer_crash_modules(since: float | None = None) -> list[str]:
    """本次运行时段内 WER 报告里的**故障模块名**（小写，去重）。

    `since` = 游戏进程启动时刻；只认 `mtime >= since - 5s` 的报告，
    否则会把上一次崩溃的报告算到这一次头上（同 `dlss5_crash_record` 的口径）。
    """
    out: list[str] = []
    try:
        from .. import diagnostics

        paths = diagnostics.wer_report_paths()
    except Exception:  # noqa: BLE001 —— 拿不到就当没有，绝不影响主流程
        return out
    for path in paths:
        try:
            if since is not None and path.stat().st_mtime < float(since) - 5:
                continue
        except OSError:
            continue
        text = _wer_text(path)
        name = ""
        for line in text.splitlines():
            # Sig[3] = 故障模块名称；Sig[0..2] 是应用程序名/版本/时间戳
            if line.startswith("Sig[3].Value="):
                name = line.split("=", 1)[1].strip()
                break
        if not name:
            continue
        name = Path(name).name.lower()
        if name and name not in out:
            out.append(name)
    return out




def _wer_named_fields(text: str) -> dict[str, str]:
    """把 WER 的 `Sig[n].Name=…` / `Sig[n].Value=…` **配对**成 `{名字: 值}`。

    为什么不直接按 `Sig[7]` 取：不同 Windows 版本的编号会漂，而名字是稳定的。
    """
    names: dict[str, str] = {}
    values: dict[str, str] = {}
    for raw in text.splitlines():
        match = _constants._WER_PAIR_RE.match(raw.strip())
        if not match:
            continue
        index, kind, value = match.group(1), match.group(2), match.group(3).strip()
        (names if kind == "Name" else values)[index] = value
    return {names[key]: value for key, value in values.items() if names.get(key)}




def _recent_wer_texts(since: float | None) -> list[tuple[Path, str]]:
    """`since` 之后的 WER 报告（(路径, 文本)），**新的在前**。"""
    try:
        from .. import diagnostics

        paths = list(diagnostics.wer_report_paths())
    except Exception:  # noqa: BLE001 —— 拿不到就当没有，绝不影响主流程
        return []
    out: list[tuple[Path, str]] = []
    for path in paths:
        try:
            if since is not None and path.stat().st_mtime < float(since) - 5:
                continue
        except OSError:
            continue
        out.append((path, _wer_text(path)))
    out.sort(key=lambda item: item[0].stat().st_mtime, reverse=True)
    return out




def wer_exception_detail(since: float | None = None) -> dict[str, str]:
    """最近一次 WER 的**异常代码 / 异常数据 / 故障模块**，并翻成人话。

    为什么需要（2026-10-06 实测）：反馈包里 WER 写着 `异常代码=c0000005`、
    `异常数据=0000000000000008` —— 那是"读 **null + 8**"（典型空指针访问对象成员）；
    只说"崩了"是分不出"空指针 / 野指针 / 堆损坏 / 栈溢出"的。
    另外 `故障模块 = StackHash_xxxx` 表示**Windows 连是哪个模块崩的都没定位到**
    （栈上没有可用模块信息）—— 这本身就是一条判据，别当成"模块就叫 StackHash"。
    """
    for _path, text in _recent_wer_texts(since):
        fields = _wer_named_fields(text)
        if not fields:
            continue
        code = (fields.get("异常代码") or fields.get("Exception Code") or "").strip().lower()
        data = (fields.get("异常数据") or fields.get("Exception Offset") or fields.get("Exception Data") or "").strip().lower()
        module = (fields.get("故障模块名称") or fields.get("故障模块")
                  or fields.get("Fault Module Name") or fields.get("Fault Module") or "").strip()
        parts: list[str] = []
        if code:
            known = _constants._EXCEPTION_NAMES.get(code)
            parts.append(f"异常代码 `{code}`" + (f" = {known}" if known else ""))
        try:
            address = int(data, 16) if data else -1
        except ValueError:
            address = -1
        if address > 0:
            if code == "c0000005" and address <= 0x1000:
                parts.append(f"异常数据 `0x{address:x}` ⇒ **读/写 null + 0x{address:x}**"
                             f"（空指针访问对象成员）")
            else:
                parts.append(f"异常数据 `0x{address:x}`（读写地址）")
        if module:
            if module.lower().startswith("stackhash"):
                parts.append(f"故障模块 `{module}` ⇒ **没能定位到是哪个模块崩的**"
                             f"（栈上没有可用模块信息）")
            else:
                parts.append(f"故障模块 `{module}`")
        return {"exception_code": code, "exception_data": data, "fault_module": module,
                "text": "；".join(parts)}
    return {}
