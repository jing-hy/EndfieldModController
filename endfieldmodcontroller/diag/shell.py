# SPDX-License-Identifier: AGPL-3.0-only
"""脚本执行（接口层）：跑一段 PowerShell 并处理超时。**永远不抛异常**。"""
from __future__ import annotations

import os
import subprocess


def powershell(script: str, *, timeout: float = 25.0) -> tuple[str, str]:
    """跑一段 PowerShell，返回 `(stdout, 错误说明)`。**永远不抛异常**。

    ⚠️ 命令前必须先把 `[Console]::OutputEncoding` 设成 UTF-8：PowerShell 5.1 默认按
    系统 ANSI（中文机 = GBK）往管道写字，而我们按 UTF-8 解码 —— 于是
    `信息: 没有运行的任务匹配指定标准` 变成一串乱码进了日志（2026-10-04 那份包里
    到处是 `��Ϣ: û�����е�����ƥ��ָ����׼��`）。反过来也一样：这里把编码统一到 UTF-8，
    中文事件描述、服务名、Mod 名才不会变成问号。
    """
    if os.name != "nt":
        return "", "非 Windows 平台，跳过"
    prefix = ("[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
              "$OutputEncoding=[System.Text.Encoding]::UTF8;")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", prefix + script],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, creationflags=creationflags,
        )
    except subprocess.TimeoutExpired:
        return "", f"超时（>{timeout:g}s）"
    except Exception as exc:  # noqa: BLE001
        return "", f"调用失败: {exc}"
    text = (result.stdout or "").strip()
    if not text and (result.stderr or "").strip():
        return "", f"stderr: {(result.stderr or '').strip()[:300]}"
    return text, ""
