# SPDX-License-Identifier: AGPL-3.0-only
"""资产**候选根与清单读取**（怎么找到随包资产、怎么把清单读出来）。

判据（哪些根算数、多个根之间怎么合并、"每一组都得有来源"）一律在
`usecases/assets/sources.py`；本文件只回答"这台机器上有哪些带 manifest.json 的目录、
某个目录的清单里写了什么"。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from ..config import PROJECT_ROOT, AppConfig

from .constants import MANIFEST_NAME

#: 本包所在包的上一级（= 仓库根 / exe 里的等同位置）。抽成模块级常量而不是
#: 每次从 `__file__` 现算：测试只要换这一个常量就能把"仓库源码目录"这个候选根挪走。
REPO_ROOT = Path(__file__).resolve().parents[2]


def manifest_path(root: Path) -> Path:
    return Path(root) / MANIFEST_NAME


def has_manifest(root: Path) -> bool:
    """这个候选根算不算数 —— 只看它有没有 manifest.json。"""
    try:
        return manifest_path(root).is_file()
    except OSError:
        return False


class Roots:
    """候选根的**全部**（按优先级），与清单的原文读取。

    ⚠️ 为什么接口层就返回"全部"而不是"第一个"（2026-10-06 定案）：清单原先只取**第一个**
    命中的根，而**数据根排在 exe 内嵌之前** ⇒ 用户那句旧的 `<数据根>/assets/` 会一直命中，
    内嵌的新清单**永远轮不到** ⇒ "只换 exe"的升级拿不到任何新增/替换的随包资产。
    实测：某个 addon 的条目不在旧清单里 ⇒ 开着一键启动也永远展不出来。
    ⇒ 现在把全部候选交出去，由用例层的 `manifest_entries()` **按条目合并**
    （数据根优先、缺的从内嵌补）。
    """

    def asset_roots(self, config: AppConfig, group: str) -> list[Path]:
        subdir = Path("assets") / group
        candidates: list[Path] = []
        # 允许用配置项覆盖根目录（个别用户会把 assets 挪到别处）
        configured = getattr(config, "nvngx_assets_dir", "") or ""
        if configured and group == "nvngx":
            candidates.append(config.resolve_path(configured))
            candidates.append(config.resolve_path(configured).parent / "dlss5")
        candidates.append(PROJECT_ROOT / subdir)
        if getattr(sys, "frozen", False):
            candidates.append(Path(sys.executable).resolve().parent / subdir)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass) / subdir)
        candidates.append(REPO_ROOT / subdir)

        found: list[Path] = []
        seen: set[Path] = set()
        for candidate in candidates:
            if candidate in seen:
                continue
            seen.add(candidate)
            if has_manifest(candidate):
                found.append(candidate)
        return found

    def group_root(self, config: AppConfig, group: str) -> Path | None:
        """某组资产目录（**优先级最高**的那个候选）—— 落盘/解压目标仍用它。"""
        roots = self.asset_roots(config, group)
        return roots[0] if roots else None

    def project_root(self) -> Path:
        """仓库根（`assets\\` 就落在它下面）—— 只有这一处取，测试换一个常量即可。"""
        return PROJECT_ROOT

    def read_manifest(self, root: Path) -> dict[str, Any]:
        try:
            return json.loads(manifest_path(root).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}


# ── 模块级函数：生产与测试按名字取用的旧入口（真实现就是上面那个无状态对象）

def asset_roots(config: AppConfig, group: str) -> list[Path]:
    return Roots().asset_roots(config, group)


def group_root(config: AppConfig, group: str) -> Path | None:
    return Roots().group_root(config, group)


def project_root() -> Path:
    return Roots().project_root()


def load_manifest(root: Path) -> dict[str, Any]:
    return Roots().read_manifest(root)
