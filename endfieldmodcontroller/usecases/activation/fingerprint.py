# SPDX-License-Identifier: AGPL-3.0-only
"""双指纹表：源指纹 + 产物指纹，用来判断"这次启动要不要重新复制这个 Mod"。"""
from __future__ import annotations

from pathlib import Path

from .ports import Ports

TABLE_NAME = "stage_fingerprints.json"

# ★★ **"没变就跳过"快路径**（2026-10-07 加）。
#    起因（用户原话）：「启动到扫除 mod 还是很慢」。实测：staging 3.5 GB / 2204 个文件，
#    其中一个大包（加载页与壁纸）就 1.9 GB ⇒ 原来的"**无条件 `rmtree` + `copytree`**"
#    每次启动都要**实打实删+拷 3.5 GB**（本机连跑两次 5.91s / 5.11s；
#    而"只遍历不复制"只要 0.02 秒 ⇒ 那 5 秒全是文件 IO，不是扫描）。
#    ⇒ 用"**源指纹 + 产物指纹**"双校验：**两边都与上次一致**才跳过。
#      只比源会漏掉"产物被外部改过"；只比产物会漏掉"源被改过"。两个都记，两个都对才跳。
#    ⚠️ 指纹只用来**决定跳过**，不参与任何校验语义 —— 拿不准（读不到、没有记录）就不跳，走原路。


def table_path(ports: Ports, staging_root: Path) -> Path:
    r"""指纹表的位置 —— **必须放在 staging 之外**。

    ⚠️ 第一版放在 `staging_root / ".mc_stage_fingerprints.json"`，结果**永远命中不了**：
    `stage_and_prepare` 开头会清理 staging（`MC_*` 与历史产物），这张表也在其中
    ⇒ 下次启动读不到 ⇒ 判据恒假 ⇒ 快路径形同虚设（实测三次 4.86 / 4.23 / 3.96 秒）。
    ⇒ 改放 `staging_root.parent.parent / "_state"`（= `<runtime>\_state`，与其它状态文件同处）。
      拿不到父级时退回原处（宁可慢，也不能写坏别处）。
    """
    staging_root = Path(staging_root)
    for candidate in (staging_root.parent.parent / "_state", staging_root.parent / "_state"):
        try:
            if ports.files.is_dir(candidate.parent):
                return candidate / TABLE_NAME
        except OSError:
            continue
    return staging_root / ".mc_stage_fingerprints.json"


def read_table(ports: Ports, staging_root: Path) -> dict[str, str]:
    """上次 stage 时记下的 `{产物目录名: "源指纹|产物指纹"}`；读不到当空表。"""
    data = ports.files.read_json(table_path(ports, staging_root))
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items()}


def write_table(ports: Ports, staging_root: Path, table: dict[str, str]) -> None:
    path = table_path(ports, staging_root)
    try:
        ports.files.mkdirs(path.parent)
        ports.files.write_json(path, table)
    except OSError:
        pass          # 写不进去只是"下次重拷一遍"，不影响正确性


def compose(source_fp: str, dest_fp: str) -> str:
    """记下这次复制后的指纹（源 + 产物），供下次启动判断"要不要重拷"。"""
    return f"{source_fp}|{dest_fp}"


def unchanged(recorded: str | None, source_fp: str, dest_fp: str) -> bool:
    """**两边都与上次一致**才允许跳过复制；拿不准（没有记录 / 算不出指纹）就不跳。"""
    if not recorded or not source_fp or not dest_fp:
        return False
    recorded_source, _, recorded_dest = recorded.partition("|")
    return recorded_source == source_fp and recorded_dest == dest_fp
