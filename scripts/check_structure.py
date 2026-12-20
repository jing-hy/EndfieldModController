#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""检查 `docs/structure/`（Normify 结构树）是否与当前源码同步。

Release / 构建前硬门禁：
  1. `docs/structure/modules/` 必须存在；
  2. `endfieldmodcontroller/**/*.py`（跳过 `__init__.py`）新增的源码文件必须登记在结构树中；
  3. 结构树登记的 `source[].path` 不能指向已删除的悬空文件；
  4. 可选 `--check-stale`：检查 git 相对 `receipt.json` / 节点 `updated_at` 是否有改动过的后端源码未同步刷新结构树。

退出码：0 = 通过；1 = 结构树缺失、有未登记模块、悬空路径或未更新。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES_DIR = ROOT / "docs" / "structure" / "modules"
BACKEND_DIR = ROOT / "endfieldmodcontroller"
_SOURCE_PATH_RE = re.compile(r'^\s*-\s*path:\s*["\']?([^"\'\r\n]+)["\']?\s*$', re.M)


def _fix_console() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except Exception:  # noqa: BLE001
        pass


def collect_structure_paths(modules_dir: Path = MODULES_DIR) -> set[str]:
    """从 `docs/structure/modules/**/*.md` 中提取所有登记的 `source[].path`。"""
    found: set[str] = set()
    for md in sorted(modules_dir.rglob("*.md")):
        if md.name == "index.md":
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        for m in _SOURCE_PATH_RE.finditer(text):
            rel = m.group(1).strip().replace("\\", "/").lstrip("./")
            if rel:
                found.add(rel)
    return found


def collect_backend_files(backend_dir: Path = BACKEND_DIR) -> set[str]:
    """收集仓库中 `endfieldmodcontroller/**/*.py`（排除 `__init__.py` 与缓存）。"""
    found: set[str] = set()
    for py in sorted(backend_dir.rglob("*.py")):
        if py.name == "__init__.py" or "__pycache__" in py.parts:
            continue
        found.add(py.relative_to(ROOT).as_posix())
    return found


def check_structure(
    *,
    modules_dir: Path = MODULES_DIR,
    backend_dir: Path = BACKEND_DIR,
    check_stale: bool = False,
) -> tuple[bool, list[str]]:
    """返回 `(ok, lines)`。"""
    errors: list[str] = []
    if not modules_dir.is_dir():
        return False, [f"缺少结构树目录：{modules_dir}"]

    registered = collect_structure_paths(modules_dir)
    backend = collect_backend_files(backend_dir)

    missing = sorted(backend - registered)
    dangling = sorted(p for p in registered if not (ROOT / p).exists())

    if missing:
        errors.append(f"有 {len(missing)} 个后端模块未登记到结构树：")
        for p in missing[:20]:
            errors.append(f"  + {p}")
        if len(missing) > 20:
            errors.append(f"  … 另有 {len(missing) - 20} 个")

    if dangling:
        errors.append(f"结构树中有 {len(dangling)} 条悬空路径（文件已不存在）：")
        for p in dangling[:20]:
            errors.append(f"  - {p}")
        if len(dangling) > 20:
            errors.append(f"  … 另有 {len(dangling) - 20} 条")

    if check_stale:
        # 比较每个已登记模块文件的最后提交时间与 docs/structure/ 的最新提交时间（若在 git 仓库里）
        try:
            st = subprocess.run(
                ["git", "log", "-1", "--format=%ct", "--", "docs/structure"],
                cwd=str(ROOT), capture_output=True, text=True, check=False,
            )
            struct_ts = int(st.stdout.strip() or "0")
            if struct_ts > 0:
                changed = subprocess.run(
                    ["git", "log", f"--since=@{struct_ts}", "--name-only", "--pretty=format:", "--",
                     "endfieldmodcontroller", "frontend/src"],
                    cwd=str(ROOT), capture_output=True, text=True, check=False,
                )
                stale_files = sorted({
                    ln.strip() for ln in changed.stdout.splitlines()
                    if ln.strip() and not ln.strip().endswith(("version.py", "component_versions.json"))
                })
                if stale_files:
                    errors.append(f"以下源码在结构树最后更新后有改动（{len(stale_files)} 个），请先刷新并同步结构树：")
                    for p in stale_files[:20]:
                        errors.append(f"  * {p}")
                    if len(stale_files) > 20:
                        errors.append(f"  … 另有 {len(stale_files) - 20} 个")
        except OSError:
            pass

    if errors:
        return False, errors
    return True, [f"结构树校验通过（已登记 {len(registered)} 条路径，覆盖 {len(backend)} 个后端模块）"]


def main() -> int:
    _fix_console()
    parser = argparse.ArgumentParser(description="校验 docs/structure/ 是否与当前源码同步")
    parser.add_argument("--check-stale", action="store_true",
                        help="同时检查源码提交是否晚于 docs/structure/ 最后一次更新")
    args = parser.parse_args()

    ok, lines = check_structure(check_stale=args.check_stale)
    for line in lines:
        print(("[结构树] " if ok else "!! ") + line, flush=True)
    if not ok:
        print("!! 请先刷新并同步结构树（normify refresh → validate → build → render → python scripts/sync_structure.py）。", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
