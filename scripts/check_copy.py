#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""界面文案的合规检查（构建与全量检查都跑这一份）。

判据**只在这里有一份**：

1. **模板裸中文 0（硬闸）**：`<template>` 里的文本节点、静态属性（`title` / `aria-label` /
   `placeholder` / `alt`）、插值 `{{ … }}` —— 含中文就必须经过 `t(...)`。注释不算。
2. **双语齐全 0（硬闸）**：源码里出现的每一个中文键（`t("…")` 的字面量、领域数据表里的串）
   都必须在英文词典里有条目 —— 缺一条，切英文那里就露出中文。
3. **报告不拦**：词典僵尸条目、超长文案（> 60 字）、模板字符串里被 `${…}` 切开的中文片段
   （那种字没法翻译，要改成整句 `t("…")`）。

`build_release.py` 以子进程方式调用本脚本（那两个脚本刻意不互相 import，见 `parse_editions`
的说明）。独立跑：`python scripts/check_copy.py [--strict] [--lint]`。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend" / "src"
EN_DIR = SRC / "lib" / "i18n" / "en"

CJK = re.compile(r"[\u4e00-\u9fff]")
#: 模板里这些属性的值也是给用户看的字。
TEXT_ATTRS = ("title", "aria-label", "placeholder", "alt")
#: 单条文案的提醒上限（只报告，不拦）。
LINE_LIMIT = 60

QUOTES = ("\"", "'", "\u0060")


def has_cjk(text: str) -> bool:
    return bool(CJK.search(text or ""))


#: 出现在这些字符之后的 `/` 是正则字面量的开始，不是除号。
REGEX_PREV = set("(,=:[!&|?{};+-*%<>~^") | {"\n", ""}


def scan_js(text: str) -> tuple[str, list[tuple[str, bool, int, int]]]:
    """去掉注释，并按 JS 词法收回字符串字面量：返回 (去注释文本, [(字面量, 是否模板串, 起, 止)])。

    同时跳过正则字面量 —— 正则里的引号（`/["']/`）不处理的话会把后面的整段源码当成字符串。
    """
    out: list[str] = []
    literals: list[tuple[str, bool, int, int]] = []
    i, n = 0, len(text)
    quote = ""
    start = 0
    while i < n:
        ch = text[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
            if ch == quote:
                literals.append((text[start:i], quote == "\u0060", start, i))
                quote = ""
                out.append(ch)
                i += 1
                continue
            out.append(ch)
            i += 1
            continue
        if ch in QUOTES:
            quote = ch
            start = i + 1
            out.append(ch)
            i += 1
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if ch == "/":
            prev = ""
            for k in range(len(out) - 1, -1, -1):
                if out[k].strip():
                    prev = out[k]
                    break
            if prev in REGEX_PREV:
                j, in_class = i + 1, False
                while j < n:
                    c = text[j]
                    if c == "\\":
                        j += 2
                        continue
                    if c == "[":
                        in_class = True
                    elif c == "]":
                        in_class = False
                    elif c == "/" and not in_class:
                        break
                    elif c == "\n":
                        break
                    j += 1
                out.append(" ")
                i = j + 1
                continue
        out.append(ch)
        i += 1
    return "".join(out), literals


def merge_concatenated(text: str, literals: list[tuple[str, bool, int, int]]) -> list[tuple[str, bool]]:
    """把 `"上半句" + "下半句"` 合成一条 —— 那种拼接出来的整串才是词典里的键。"""
    merged: list[list] = []
    for value, is_template, start, end in literals:
        if merged:
            prev = merged[-1]
            gap = text[prev[3]:start]
            if not prev[1] and not is_template and re.fullmatch(r"[\s+'\"]*", gap):
                prev[0] += value
                prev[3] = end
                continue
        merged.append([value, is_template, start, end])
    return [(item[0], item[1]) for item in merged]


def strip_markup(text: str) -> str:
    """去掉标签（含属性），只留标签之间的文本；属性里的箭头函数不会提前截断。"""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        if text[i] != "<":
            out.append(text[i])
            i += 1
            continue
        quote = ""
        j = i + 1
        while j < n:
            ch = text[j]
            if quote:
                if ch == quote:
                    quote = ""
            elif ch in ("\"", "'"):
                quote = ch
            elif ch == ">":
                break
            j += 1
        i = j + 1
        out.append("\n")
    return "".join(out)


INTERP = re.compile(r"\{\{(.*?)\}\}", re.S)
ATTR = re.compile(r"(?<![\w:-])([\w-]+)\s*=\s*(\x22[^\x22]*\x22|\x27[^\x27]*\x27)")
EN_ENTRY = re.compile(r"(?m)^\s*([\"'\u0060])((?:\\.|(?!\1).)*?)\1\s*:")
T_CALL = re.compile(r"\bt\(\s*([\"'\u0060])((?:\\.|(?!\1).)*?)\1", re.S)
SPLICE = re.compile(r"\$\{[^}]*\}", re.S)


def scan_file(path: Path) -> tuple[set[str], list[str], list[str]]:
    """返回 (文件里的中文键, 模板裸中文问题, 拼装片段提醒)。"""
    raw = path.read_text(encoding="utf-8")
    problems: list[str] = []
    spliced: list[str] = []
    keys: set[str] = set()

    if path.suffix == ".vue":
        match = re.search(r"<template>(.*)</template>", raw, re.S)
        template = match.group(1) if match else ""
        script = (raw[:match.start()] + raw[match.end():]) if match else raw
    else:
        template, script = "", raw

    if template:
        clean = re.sub(r"<!--.*?-->", "", template, flags=re.S)
        # 模板插值里的 t("…") 也是键（脚本段扫不到它）
        for match in T_CALL.finditer(clean):
            if has_cjk(match.group(2)):
                keys.add(match.group(2))
        for line in strip_markup(re.sub(r"\{\{.*?\}\}", " ", clean, flags=re.S)).splitlines():
            if has_cjk(line):
                problems.append(f"{path.name}: 文本节点 '{line.strip()[:40]}'")
        for attr in ATTR.finditer(clean):
            name, value = attr.group(1), attr.group(2)[1:-1]
            if name in TEXT_ATTRS and has_cjk(value) and "t(" not in value:
                problems.append(f"{path.name}: 静态属性 {name}='{value[:40]}'")
        for interp in INTERP.finditer(clean):
            expr = interp.group(1)
            if has_cjk(expr) and not re.search(r"\bt\(", expr):
                problems.append(f"{path.name}: 插值 '{{{{{expr.strip()[:40]}}}}}'")

    cleaned = re.sub(r"<style[^>]*>.*?</style>", "", script, flags=re.S)
    # .vue 的 HTML 注释可能夹在 script 之外（标签之间），里面的引号会被词法当成字符串
    cleaned = re.sub(r"<!--.*?-->", "", cleaned, flags=re.S)
    _, literals = scan_js(cleaned)
    for value, is_template in merge_concatenated(cleaned, literals):
        if not has_cjk(value):
            continue
        if is_template and "$" in value:
            keys.update(match.group(2) for match in T_CALL.finditer(value) if has_cjk(match.group(2)))
            rest = SPLICE.sub(" ", value)
            if has_cjk(rest):
                spliced.append(f"{path.name}: 拼装片段 '{rest.strip()[:40]}'")
            continue
        keys.add(value)
    return keys, problems, spliced


#: 演示夹具与开发用预览页：里面的中文是假数据 / 开发样品，不判"裸中文"，
#: 但它们用到的键仍算"在用"（否则对应的词典条目会被误判成僵尸）。
SKIP = {"lib/bridge/fixtures.ts", "lib/bridge/mock.ts", "pages/UiPreviewPage.vue"}


def iter_sources() -> list[Path]:
    out: list[Path] = []
    for path in sorted(SRC.rglob("*")):
        if path.suffix not in (".vue", ".ts", ".js") or "i18n" in path.parts:
            continue
        out.append(path)
    return out


def en_keys() -> set[str]:
    keys: set[str] = set()
    if not EN_DIR.is_dir():
        return keys
    for path in sorted(EN_DIR.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        _, literals = scan_js(text)
        for value, _ in merge_concatenated(text, literals):
            if has_cjk(value):
                keys.add(value)
    return keys


def check(root: Path | None = None) -> tuple[list[str], list[str], list[str]]:
    """返回 (硬问题, 提醒, 统计行)。"""
    global SRC, EN_DIR
    base = Path(root) if root else ROOT
    saved = (SRC, EN_DIR)
    SRC, EN_DIR = base / "frontend" / "src", base / "frontend" / "src" / "lib" / "i18n" / "en"
    try:
        used: set[str] = set()          # 正式界面用到的键（判裸中文与缺英文）
        used_all: set[str] = set()      # 再加上演示夹具 / 预览页（只用于判僵尸）
        bare: list[str] = []
        spliced: list[str] = []
        for path in iter_sources():
            keys, problems, fragments = scan_file(path)
            used_all |= keys
            if path.relative_to(SRC).as_posix() in SKIP:
                continue
            used |= keys
            bare.extend(problems)
            spliced.extend(fragments)
        dictionary = en_keys()
    finally:
        SRC, EN_DIR = saved

    missing = sorted(used - dictionary)
    zombie = sorted(dictionary - used_all)
    hard = list(bare) + [f"缺英文：'{key[:50]}'" for key in missing]
    warn = list(spliced)
    warn += [f"词典僵尸条目：'{key[:40]}'" for key in zombie]
    warn += [f"超长文案（{len(key)} 字）：'{key[:40]}…'" for key in sorted(used) if len(key) > LINE_LIMIT]
    stats = [
        f"源码中文键 {len(used)} 条 / 英文词典 {len(dictionary)} 条",
        f"模板裸中文 {len(bare)} 处 / 缺英文 {len(missing)} 条 / 拼装片段 {len(spliced)} 处 / 僵尸条目 {len(zombie)} 条",
    ]
    return hard, warn, stats


def _fix_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="界面文案合规检查")
    parser.add_argument("--strict", action="store_true", help="有问题时返回 1（给构建门禁）")
    parser.add_argument("--lint", action="store_true", help="连僵尸条目、超长文案、拼装片段一起打印")
    args = parser.parse_args(argv)
    _fix_console()
    hard, warn, stats = check()
    for line in stats:
        print(line)
    for line in hard:
        print("!! " + line)
    if args.lint:
        for line in warn:
            print("   " + line)
    if hard and args.strict:
        print("⚠ 上面是界面文案的硬问题（模板裸中文 / 缺英文），改完再构建。")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
