# SPDX-License-Identifier: AGPL-3.0-only
"""`scripts/sync_structure.py` 的替换语义（2026-12-06 实测事故的回归）。

**事故**：替换是「rmtree(dst) → rename(.new → dst)」，中途进程被杀（调用超时）之后，
仓库里的 `docs/structure/` 整个不见了、只剩 `docs/structure.new/` —— 下一次提交就会
把结构树删掉推出去。现在改成两次 rename（先 dst→.old、再 .new→dst），并自带中断自愈。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync_structure.py"
spec = importlib.util.spec_from_file_location("sync_structure", SCRIPT)
assert spec and spec.loader
sync_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_mod)


def _make_src(root: Path) -> Path:
    src = root / "src"
    (src / "modules" / "demo").mkdir(parents=True)
    (src / "modules" / "demo" / "a.md").write_text("A", encoding="utf-8")
    (src / "tree.json").write_text("{}", encoding="utf-8")
    return src


def test_sync_replaces_target_and_leaves_no_leftovers(tmp_path: Path):
    src = _make_src(tmp_path)
    dst = tmp_path / "docs" / "structure"
    dst.mkdir(parents=True)
    (dst / "old.md").write_text("旧内容", encoding="utf-8")

    files, _size = sync_mod.sync(src, dst)
    assert files == 2, files
    assert (dst / "modules" / "demo" / "a.md").read_text(encoding="utf-8") == "A"
    assert not (dst / "old.md").exists(), "旧文件应当被整份替换掉"
    assert not dst.with_name(dst.name + ".new").exists(), "中转目录不该残留"
    assert not dst.with_name(dst.name + ".old").exists(), "备份目录不该残留"


def test_recovers_when_previous_swap_was_interrupted(tmp_path: Path):
    """★ 上次在两次 rename 之间被杀：dst 不存在、.old 是旧内容 ⇒ 先还原再同步。"""
    src = _make_src(tmp_path)
    dst = tmp_path / "docs" / "structure"
    backup = dst.with_name(dst.name + ".old")
    backup.mkdir(parents=True)
    (backup / "keep.md").write_text("旧内容", encoding="utf-8")
    assert not dst.exists()

    sync_mod.sync(src, dst)
    assert dst.is_dir(), "目标目录没被恢复"
    assert (dst / "modules" / "demo" / "a.md").is_file()
    assert not (dst / "keep.md").exists(), "自愈后仍应整份替换成新内容"
    assert not backup.exists()
