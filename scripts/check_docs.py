# SPDX-License-Identifier: AGPL-3.0-only
"""对外文档与 skill 的合规检查（构建与全量检查都跑这一份）。

只判两件事，判据**只在这里有一份**：

1. **版本行**：中英四份文档的「当前版本」行、发布说明的标题行，必须与发版口径一致 ——
   `version.py` 是 beta 时停在**线上最新正式 Release**，是正式号时必须等于它。
2. **skill 只放现状与判据**：不许出现具体日期、不许写"发生过什么"。

`build_release.py` 以子进程方式调用本脚本（那两个脚本刻意不互相 import，见
`build_release.py` 里 `parse_editions` 的说明）。独立跑：`python scripts/check_docs.py`。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: 「文档路径 → 版本那一行的正则」，括号里是版本号。beta 期这些行停在线上最新正式 Release。
VERSION_SOURCES: tuple[tuple[str, str], ...] = (
    ("README.md", r"当前版本\s*<b>([^<]+)</b>"),
    ("README.en.md", r"Current version\s*<b>([^<]+)</b>"),
    ("docs/README.detailed.md", r"当前版本\s*\*\*([^*]+)\*\*"),
    ("docs/README.en.md", r"Current version\s*\*\*([^*]+)\*\*"),
    ("RELEASE_NOTES.md", r"(?m)^#\s*v?(\d[^\s]*)"),
)

#: skill 里不许出现的东西：具体日期、历史叙述。规范只放"现在怎么判断"。
SKILL_FORBIDDEN: tuple[tuple[str, str], ...] = (
    (r"20\d{2}\s*[-/.年]", "具体日期"),
    (r"返工出处|当时|曾经|上次|历史记录|演变过程", "历史叙述"),
)

SKILLS_DIR = Path(".agents") / "skills"
VERSION_PY = Path("endfieldmodcontroller") / "version.py"


def _fix_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass


def _plain_version(value: str) -> str:
    """`v1.7.5-beta.2` → `1.7.5`（去前缀与小版本后缀）。"""
    return re.split(r"[-+]", str(value or "").strip().lstrip("vV"))[0].strip()


def _version_key(value: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", _plain_version(value))) or (0,)


def read_version(root: Path) -> str:
    text = (root / VERSION_PY).read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    if not match:
        raise SystemExit(f"!! {VERSION_PY} 里找不到 __version__")
    return match.group(1)


def latest_official_tag(root: Path) -> str:
    """本地 tag 里最新的**正式**版本号；取不到返回空串。只读本地，不联网。"""
    try:
        result = subprocess.run(
            ["git", "tag", "-l", "v*"],
            cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    except OSError:
        return ""
    best = ""
    for line in (result.stdout or "").splitlines():
        tag = line.strip()
        if not tag or re.search(r"[-+]", tag):
            continue                      # 预发布 tag 不算「最新 Release」
        if not best or _version_key(tag) > _version_key(best):
            best = _plain_version(tag)
    return best


def expected_version(root: Path, version: str | None = None) -> str:
    """版本行该写什么：正式号就写它；beta 期停在最新正式 Release。"""
    current = version or read_version(root)
    if re.search(r"[-+]", str(current or "")):
        latest = latest_official_tag(root)
        return latest or _plain_version(current)
    return current


def check_versions(root: Path, version: str | None = None) -> list[str]:
    expected = expected_version(root, version)
    problems: list[str] = []
    for relative, pattern in VERSION_SOURCES:
        path = root / relative
        if not path.is_file():
            problems.append(f"{relative}：文件不存在")
            continue
        match = re.search(pattern, path.read_text(encoding="utf-8"))
        if not match:
            problems.append(f"{relative}：找不到版本那一行")
        elif match.group(1).strip() != expected:
            problems.append(f"{relative}：写的是 {match.group(1).strip()}，应为 {expected}")
    return problems


def skill_files(root: Path) -> list[Path]:
    base = root / SKILLS_DIR
    if not base.is_dir():
        return []
    return sorted(base.rglob("*.md"))


def check_skills(root: Path) -> list[str]:
    problems: list[str] = []
    for path in skill_files(root):
        relative = path.relative_to(root).as_posix()
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for pattern, label in SKILL_FORBIDDEN:
                if re.search(pattern, line):
                    problems.append(f"{relative}:{line_no}：skill 不写{label} —— {line.strip()[:60]}")
    return problems


def run(root: Path, version: str | None = None) -> list[str]:
    return check_versions(root, version) + check_skills(root)


def main(argv: list[str] | None = None) -> int:
    _fix_console()
    parser = argparse.ArgumentParser(description="检查对外文档的版本行与 skill 规范")
    parser.add_argument("--root", default=str(ROOT), help="仓库根（默认本脚本上一级）")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    print(f"版本口径：{expected_version(root)}（version.py = {read_version(root)}）", flush=True)
    problems = run(root, None)
    if problems:
        print("!! 对外文档 / skill 不合规：", flush=True)
        for item in problems:
            print(f"     {item}", flush=True)
        return 1
    print(f"版本行与 skill 规范一致（{len(VERSION_SOURCES)} 份文档 / {len(skill_files(root))} 个 skill）", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
