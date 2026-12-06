#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""把 normify 结构树同步进仓库：`docs/structure/`。

**用户要求（2026-10-03）**：「还有结构树也一起上传」。
结构数据原本只落在 dsh 的 profile 目录里（`~/.dsh/profiles/desktop/normify-modecontroller`，
刻意不进 git、不污染仓库）；现在**每次推送都整份同步到仓库**，别人 clone 下来就能直接用
normify 工具打开看架构图，也能跟着源码一起 diff。

同步内容：`modules/**`、`renders/**`、`policy.yml`、编译产物
（`tree.json` / `outline.md` / `api-index.json` / `receipt.json`）与渲染出来的 `normify.html`。

用法：
    python scripts/sync_structure.py                # 同步（默认源见下）
    python scripts/sync_structure.py --dry-run      # 只看会同步多少个文件
    python scripts/sync_structure.py --src <目录>   # 换结构树目录
环境变量 `MC_STRUCTURE_DIR` 也能指定源目录。
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = Path(os.environ.get("MC_STRUCTURE_DIR")
                   or Path(os.environ.get("USERPROFILE", str(Path.home())))
                   / ".dsh" / "profiles" / "desktop" / "normify-modecontroller")
DEFAULT_DST = ROOT / "docs" / "structure"
# 只搬"结构数据 + 产物"，不搬别的东西（dsh 的 profile 目录里可能有别的文件）
PATTERNS = ("modules", "renders", "policy.yml", "tree.json", "outline.md",
            "api-index.json", "receipt.json", "normify.html")


def sync(src: Path, dst: Path, *, dry_run: bool = False) -> tuple[int, int]:
    """整份同步，返回（文件数, 字节数）。目标目录先清空，避免删掉的模块留在仓库里。"""
    if not (src / "modules").is_dir():
        raise FileNotFoundError(f"不是结构数据目录（没有 modules/）：{src}")
    files = 0
    size = 0
    plan: list[tuple[Path, Path]] = []
    for name in PATTERNS:
        item = src / name
        if not item.exists():
            continue
        if item.is_dir():
            for path in sorted(item.rglob("*")):
                if path.is_file():
                    plan.append((path, dst / name / path.relative_to(item)))
        else:
            plan.append((item, dst / name))
    for path, _target in plan:
        files += 1
        size += path.stat().st_size
    if dry_run:
        return files, size

    staging = dst.with_name(dst.name + ".new")
    backup = dst.with_name(dst.name + ".old")

    # ⚠️ 中断自愈（2026-12-06 实际踩到）：替换是「dst → .old」「.new → dst」两次 rename，
    #    如果在两次之间被杀（进程超时 / 用户关窗口），仓库里会出现"docs/structure 不见了、
    #    只剩 structure.new"。先在这里把 .old 还原回去，再继续同步。
    if not dst.exists() and backup.exists():
        print("[structure] 上次替换被中断，先把备份还原回 docs/structure")
        backup.rename(dst)

    if dst.exists():
        # ⚠️ **不许"先整份删掉再复制"**（2026-10-04 修）：中途失败（文件被占用/权限/磁盘满）
        # 会让仓库里的 `docs/structure/` 只剩空目录，而 `push.py` 随后会把这次"删除"
        # 提交并推送出去。改成"先复制到临时目录 → 两次 rename 替换"。
        # ⚠️ 也**不许** rmtree(dst) 再 rename（2026-12-06 修）：rmtree 与 rename 之间有个
        #    "dst 完全不存在"的窗口，正好在那里被杀就成了上面那种状态。改成先把 dst
        #    rename 成 .old（瞬间完成），再把 .new rename 成 dst —— 全程要么有旧的、
        #    要么有新的，不存在"都没有"的窗口。
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True, exist_ok=True)
        for path, target in plan:
            relative = target.relative_to(dst)
            staged = staging / relative
            staged.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, staged)
        if backup.exists():
            shutil.rmtree(backup)
        dst.rename(backup)
        staging.rename(dst)
        shutil.rmtree(backup)
        return files, size
    for path, target in plan:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    return files, size


def main() -> int:
    parser = argparse.ArgumentParser(description="把 normify 结构树同步进 docs/structure/")
    parser.add_argument("--src", default=str(DEFAULT_SRC))
    parser.add_argument("--dst", default=str(DEFAULT_DST))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    src = Path(args.src)
    dst = Path(args.dst)
    if not (src / "modules").is_dir():
        # 结构树不在（别人 clone 下来跑）⇒ 静默跳过，绝不阻断 push
        print(f"[structure] 没有结构树 {src}，跳过（不影响推送）")
        return 0
    files, size = sync(src, dst, dry_run=args.dry_run)
    verb = "将同步" if args.dry_run else "已同步"
    print(f"[structure] {verb} {files} 个文件 / {size / 1024:.0f} KB → {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
