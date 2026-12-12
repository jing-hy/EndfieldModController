# SPDX-License-Identifier: AGPL-3.0-only
"""地址清洗与文件名推断：**纯字符串判断**（拆 URL 的动作走端口，自己不 import urllib）。

用户 2026-10-02：下载源 = 「给个输入框输入网址」。所以这里回答两个问题：
收哪些链接（只认 http/https，别的协议一律丢）、推不出名字时叫什么（不猜，给 hash 名）。
"""
from __future__ import annotations

import hashlib
import re
from typing import Iterable

from . import ports as _ports

#: URL 里不能出现在文件名里的字符（Windows 上会直接创建失败）。
_ILLEGAL = re.compile(r'[\\/:*?"<>|]+')
#: 分隔符：一行一个，也容忍空格 / 逗号。
_SEPARATORS = re.compile(r"[\s,]+")
#: 超长名（有些 CDN 会塞很长的签名段）截到这个长度以内。
MAX_NAME_LENGTH = 120
#: 截断时留给后缀的余量。
MAX_STEM_LENGTH = 100


def parse_urls(ports: _ports.Ports, text: str | Iterable[str]) -> list[str]:
    """从输入框文本里挑出合法链接（一行一个；也容忍空格/逗号分隔），去重且保持顺序。

    只接受 http / https —— 别的协议（file: / ftp: …）一律丢掉，
    免得"下载"变成"从本机任意路径取文件"。
    """
    if not isinstance(text, str):
        text = "\n".join(str(item) for item in text)
    found: list[str] = []
    seen: set[str] = set()
    for raw in _SEPARATORS.split(text.strip()):
        candidate = raw.strip().strip("<>\"'")
        if not candidate:
            continue
        scheme, netloc, _path = ports.naming.url_parts(candidate)
        if scheme.lower() not in ("http", "https") or not netloc:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        found.append(candidate)
    return found


def file_name_from(ports: _ports.Ports, url: str) -> str:
    """从 URL 末段推断落盘文件名（去掉 query、还原 %xx、清掉非法字符）。

    推不出名字（末段为空或只有 /）时给 mod_<8位hash>，没有后缀 ⇒ 会被判成
    "需手动解压"，让用户自己看 —— 不猜、也不假装认识。
    """
    _scheme, _netloc, path = ports.naming.url_parts(url)
    last = ports.naming.unquote(str(path).rstrip("/").rsplit("/", 1)[-1])
    last = _ILLEGAL.sub("_", last).strip(" .")
    if not last:
        last = "mod_" + hashlib.sha256(str(url).encode("utf-8")).hexdigest()[:8]
    if len(last) > MAX_NAME_LENGTH:
        stem, dot, ext = last.rpartition(".")
        keep = stem[:MAX_STEM_LENGTH]
        last = f"{keep}.{ext}" if dot else keep
    return last


def suffix_of(name: str) -> str:
    """小写后缀（.RAR → .rar）；没有后缀给空串。

    只认**最后一段**（a.b/c 没有后缀）—— 与 pathlib.Path(name).suffix 同口径。
    """
    text = str(name).replace("\\", "/").rsplit("/", 1)[-1]
    dot = text.rfind(".")
    if dot <= 0 or dot == len(text) - 1:
        return ""
    return text[dot:].lower()
