# SPDX-License-Identifier: AGPL-3.0-only
"""发版闸：v2 重构期间**禁止**跑发布链路（2026-12-06）。

为什么要有它：`v2` 是并行重构线，`main` 才持有稳定基线；重构没结束就发 Release
会把半成品推给用户。真源是仓库根的 `RELEASE_DISABLED`（存在即禁止，删掉即恢复）。

被拦的三个入口：
  * `scripts/build_release.py --release`（发版构建）
  * `scripts/prepare_release.py`（备附件 + 打印上传指引）
  * `scripts/upload_release_assets.py`（真正上传）

**测试构建不受影响**（`build_release.py` 不带 `--release`）—— v2 上仍要能构建验证。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLAG = ROOT / "RELEASE_DISABLED"


def blocked_reason() -> str:
    """被禁用则返回原因文本（取标记文件里第一行非注释内容），否则空串。"""
    if not FLAG.exists():
        return ""
    try:
        lines = FLAG.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "发布链路已禁用（RELEASE_DISABLED 存在但读不出来）"
    note = next((l.strip() for l in lines if l.strip() and not l.lstrip().startswith("#")), "")
    return note or "发布链路已禁用"


def ensure_release_allowed(script: str) -> None:
    """发布链路入口闸：被禁用时**直接退出**，不留半截动作。"""
    reason = blocked_reason()
    if not reason:
        return
    raise SystemExit(
        f"!! {script} 已停用：{reason}\n"
        f"   恢复方法：删掉仓库根的 RELEASE_DISABLED（v2 合回 main、准备发版时再删）"
    )
