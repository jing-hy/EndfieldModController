# SPDX-License-Identifier: AGPL-3.0-only
"""这条线路给的到底是不是安装包？—— 在**探测阶段**就判死，别等整包下完再让 sha256 发现。

2026-11-07 实测：一批镜像对 Release 资产返回 `HTTP 200 + text/html`，旧代码把网页当 zip
老老实实下完（用户白等 15 秒）。所以这里看 Content-Type 与首字节签名。"""
from __future__ import annotations

from ...net.constants import _PAYLOAD_MAGIC

def _looks_like_html(head: bytes) -> bool:
    text = (head or b"")[:64].lstrip().lower()
    return text.startswith(b"<!doctype") or text.startswith(b"<html") or text.startswith(b"<")


def validate_payload(head: bytes, content_type: str, name: str = "") -> tuple[bool, str]:
    """这条线路返回的**是不是真安装包**？返回 `(可信, 原因)`。

    ⚠️ 2026-11-07 实测动因（用户报「白等」）：一批镜像对 Release 资产返回
    **HTTP 200 + text/html**（错误页 / 限流页 / 跳转页）。旧代码只问"下完了吗"，
    于是把 HTML 当 zip 老老实实下完 ⇒ 最后 `sha256 校验失败` ⇒ 白等十几秒再换线；
    HTML 恰好很小时连校验都可能糊过去，走到解压才炸。
    现在在 **probe 阶段**（已经发出的那个请求）就用首字节 / Content-Type 判死，
    而且这条线路会被记成坏线路，下次直接跳过。
    """
    ctype = (content_type or "").lower()
    if ctype.startswith("text/html") or ctype.startswith("application/xhtml"):
        return False, f"返回的是网页（Content-Type: {content_type}）"
    if _looks_like_html(head):
        return False, "返回的内容是 HTML（不是安装包）"
    suffix = ""
    low = (name or "").lower()
    for ext in _PAYLOAD_MAGIC:
        if low.endswith(ext):
            suffix = ext
            break
    if suffix and head:
        accepted = _PAYLOAD_MAGIC[suffix]
        if not any(head.startswith(magic) for magic in accepted):
            shown = " ".join(f"{b:02X}" for b in head[:4])
            return False, f"内容不是 {suffix} 包（首字节 {shown}）"
    return True, ""
