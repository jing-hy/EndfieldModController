# SPDX-License-Identifier: AGPL-3.0-only
"""界面提示文案的唯一来源（#64；原 #56「硬编码中文集中」并过来）。

**为什么要集中**：同一句话此前散在几十个模块里各写一份（「未定位到游戏目录」12 处、
「没有找到游戏目录」10 处…），改一处措辞要满仓找；`"下载失败：" + 名字` 这类拼接
还把中文写进了流程。现在流程只写**键**，文案在本包下按域分文件。

**用法**

    from .messages import msg                   # 同域内（相对导入看所处层级）
    from ..messages import msg                  # 子包里

    return {"ok": True, "message": msg("download.queued")}
    return {"ok": False, "message": msg("download.failed", name=name)}

**约定**

- 键是 `域.语义`，全小写点分；一个键只对应一句文案，跨域重复的提成公共键（`common.*`）。
- 模板写 `{名字}` 占位，由 `msg()` 用关键字参数填充；不要再在调用点拼中文。
- 只收**给用户看的字**：弹窗正文、通知、失败原因的人话。
  不收：日志正文、协议键（`MC_Panel` 等）、ini 段名与键、命令行参数、docstring、
  调试输出、标签数据表（角色分类名、热键名这类"数据"不是"提示"）。
- 找不到键时**返回键本身**：界面上会一眼看出漏登记，`tests/architecture/test_messages_centralized.py`
  也会把它钉红。

**分层**：本包是纯数据 + 一个格式化函数，**不 import 任何项目模块**，任何层都可以用。
"""
from __future__ import annotations

from . import diagnostics, domains, downloads, library, runtime, ui

#: 全部文案（各域片段合并；键重复会在导入期就报出来，别偷偷覆盖）。
MESSAGES: dict[str, str] = {}
for _part, _name in ((ui, "ui"), (library, "library"), (downloads, "downloads"),
                     (domains, "domains"), (runtime, "runtime"), (diagnostics, "diagnostics")):
    for _key, _text in _part.MESSAGES.items():
        if _key in MESSAGES:
            raise RuntimeError(f"文案键重复：{_key}（{_name} 与已登记的同名键冲突）")
        MESSAGES[_key] = _text


def msg(key: str, **params: object) -> str:
    """取一条提示文案并按参数填充；找不到键就返回键本身（不静默给空串）。"""
    text = MESSAGES.get(key)
    if text is None:
        return key
    if not params:
        return text
    try:
        return text.format(**params)
    except (KeyError, IndexError, ValueError):
        # 模板与调用点对不上时**不要炸**：把原文交出去，日志侧能看出漏填
        return text


__all__ = ["MESSAGES", "msg"]
