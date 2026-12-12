# SPDX-License-Identifier: AGPL-3.0-only
"""给**人看的**下载信息侧车：`download-info.json`（写进这个 Mod 自己的文件夹）。

用户 2026-10-02 原话：「还有每个 mod 文件夹内都要保存下载地址、时间这些信息」。
键名用中文、值保持原样 —— 这份文件是**给人看的**（出问题时能一眼看出这个包是哪个版本、
从哪个页面来的），不是给程序读的配置。
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

from .constants import DOWNLOAD_INFO_NAME


def write_download_info(mod_dir: Any, *, source_url: str = "", file_url: str = "",
                        file_name: str = "", title: str = "", author: str = "",
                        version: str = "", game: str = "", page: str = "",
                        site: str = "", site_category: str = "") -> Path | None:
    """写一份「从哪下的、什么时候下的」；**不动目录里其它任何东西**，失败返回 `None`。"""
    mod_dir = Path(mod_dir)
    if not mod_dir.is_dir():
        return None
    payload: dict[str, str] = {
        "下载时间": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if source_url:
        payload["来源网址"] = source_url          # 用户粘进来的那个（香蕉网常是页面地址）
    if file_url:
        payload["文件网址"] = file_url            # 实际下载的直链
    if file_name:
        payload["文件名"] = file_name
    if site:
        payload["站点"] = site
    if title:
        payload["标题"] = title
    if author:
        payload["作者"] = author
    if version:
        payload["版本"] = version
    if game:
        payload["所属游戏"] = game
    if page:
        payload["页面"] = page
    if site_category:
        # 香蕉网的网站分类（如 `Skins / Operators / Arcane`）—— 用户 2026-10-04 要求接进来。
        # 机器读的那份（含 root=皮肤/UI 判定）写在 `mod.meta.json` 里，见 api 的入库流程。
        payload["网站分类"] = site_category
    target = mod_dir / DOWNLOAD_INFO_NAME
    try:
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
    except OSError:
        return None
    return target
