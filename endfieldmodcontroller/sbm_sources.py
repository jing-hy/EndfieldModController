# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇（SecondaryMotion / sbm）的**纯布局原语**：随包载荷在哪、部署源候选有哪些、挑第一个存在的。

为什么单列一个模块（2026-12-08 v2 重构 · 卡「配置与路径」）：

配置在**一次性迁移**里要回答一个问题——「注入源里到底有没有 `plugin\\sbm.dll`」，
有才把乳摇切到 XXMI 注入库（见 `config.secondary_motion_dll` 的说明）。原先这个判断是
`config.py` 在函数**内部** `from . import secondary_motion` 才拿到的，而
`secondary_motion.py` 顶层又 `from .config import AppConfig` —— 两个模块互相 import，
靠延迟导入压着。延迟导入只是把环藏起来，不是消除环：任何一边在导入期取值就会炸，
单测也永远只能测「碰巧先导入了谁」的那个顺序。

把**不认 AppConfig 的那部分**搬到这里之后：

    config 门面 ──▶ adapters/config_ports ──▶ sbm_sources   （纯布局，谁都不认）
    secondary_motion ─────────────────────────▶ sbm_sources   （同一份原语）
    secondary_motion ──▶ config 门面（只要 AppConfig 类型，单向）

于是环消失、实现只有一份，`secondary_motion` 的旧私有名（`_assets_root` / `_source_candidates`
`/ _pick`）仍按原签名转调这里，内部 8 个调用点与既有测试零改动。
"""
from __future__ import annotations

from pathlib import Path

#: 插件本体名（loader 从 `plugin\\` 下加载它）。
PLUGIN_NAME = "sbm.dll"


def assets_root(data_root: Path | str | None) -> Path | None:
    """数据根下的 `assets`；不知道数据根时返回 None（调用方回退到自己的源码布局）。

    ⚠️ **不能用 `Path(__file__).resolve().parents[1]` 当唯一来源** —— 打包成单文件 exe 之后
    `__file__` 指向 PyInstaller 的临时解压目录（`sys._MEIPASS`），而 `assets` 既没打进
    exe、也不在那个临时目录里，于是 **exe 版永远报「找不到 sbm 注入源」**，表现为
    「自动安装不会装 sbm」（用户 2026-09-29 实测反馈）。

    `assets` 和 `config.json` / `runtime` / `library` 一样位于**数据根**（exe 所在目录），
    所以优先用数据根，找不到才回退到源码布局。

    ⚠️ **即使 `assets` 还不存在也要返回它**（2026-10-01 修）：早先调用方加了 `is_dir()`
    判断，于是在「数据根还没有 assets」（恰恰是最需要靠下载补上、也最需要往里写数据的那一刻）
    会退回 `_MEIPASS\\assets` —— 调用方（如 `sbm_data_sync`）就会把数据写进 PyInstaller 的
    **临时解压目录**，退出即丢。真实诊断包日志实测：写到
    `…\\Temp\\_MEI00004bdc2\\assets\\secondary_motion\\data`。
    """
    if data_root is None:
        return None
    return Path(data_root) / "assets"


def source_candidates(*roots: Path | str | None) -> list[Path]:
    """把候选源按**调用方给的顺序**过滤成"确实存在的目录"。

    调用方按优先级传入（随包 assets 的 `secondary_motion` 在前、乳摇工具目录在后），这里只负责
    "存在性过滤 + 保序"，不自己决定谁优先 —— 于是乳摇侧可以继续用自己的 `_assets_root`
    （它是既有测试的打桩点，见 `tests/reshade-dlss/test_sbm_plugin_sync.py`），配置侧则用
    数据根拼出同一个候选表，两边共用同一份过滤逻辑。

    为什么是「逐文件挑选」而不是「选一个源」（2026-09-29 端到端实测）：一开始写的是选一个源，
    结果测试环境里**工具目录存在但内容不全**（只有插件本体、没有 data/presets）→ 整个源被判成
    工具目录、assets 反而没被用上 → `characters.default.json` 补不进去。所以改为：每个文件
    各自在候选列表里找**第一个存在的**，两个源互补（见 `pick`）。
    """
    found: list[Path] = []
    for root in roots:
        if root is None:
            continue
        candidate = Path(root)
        if candidate.is_dir():
            found.append(candidate)
    return found


def pick(candidates: list[Path], *relative: str) -> Path | None:
    """在候选源里找第一个存在的文件，例如 `pick(cands, "plugin", "sbm.dll")`。"""
    for base in candidates:
        path = base.joinpath(*relative)
        if path.is_file():
            return path
    return None


def deploy_roots(data_root: Path | str | None, tool_dir: Path | str | None) -> list[Path]:
    """部署源候选表（**随包 assets 优先**，其次乳摇工具目录）。

    配置侧（一次性迁移判"能不能切注入库"）与乳摇侧共用这一条顺序；乳摇侧如果已经有自己的
    根（它要保留 `_assets_root` 这个打桩点），直接用 `source_candidates(...)` 传进来即可。
    """
    root = assets_root(data_root)
    return source_candidates((root / "secondary_motion") if root is not None else None, tool_dir)


def injection_source(*, data_root: Path | str | None, tool_dir: Path | str | None,
                     name: str = PLUGIN_NAME) -> Path | None:
    """注入源里那份 `plugin/<name>`（没有则 None）—— 配置迁移判"能不能切注入库"的唯一入口。"""
    return pick(deploy_roots(data_root, tool_dir), "plugin", name)
