# SPDX-License-Identifier: AGPL-3.0-only
"""「替换自己」的唯一顺序 —— **这一段顺序只写在这里，别处不许再写一份**。

    ① 打包运行检查（源码运行不支持自动替换）
    ② 选定载荷（指定 -> 否则 _update 里本形态最新那份）
    ③ 过期校验（exe 载荷要严格核 size + sha256）
    ④ zip 载荷先把里面的 exe 解出来
    ⑤ 写待替换副本 <target>.new（rename 进位，避免半截文件）
    ⑥ 写 VBS 脚本（纯 ASCII + 无 BOM）
    ⑦ 起脚本宿主（wscript，隐藏执行；退出后由脚本换 exe 并重启）
    ⑧ 记安装记录（"这一份装过" —— 判"装了没生效"的唯一依据）

Windows 下**正在运行的 exe 无法覆盖自己**，所以真正的换文件在 ⑦ 之后由 VBS 完成；
本函数只负责"把一切准备好并让它开始跑"。任何一步失败都走 `_fail`（**必须落日志**：
2026-10-06 反馈者"手动按重启也没用"，而当时所有失败分支一个字都不写日志）。
"""
from __future__ import annotations

import time
import zipfile
from pathlib import Path
from typing import Any

from ...appupdate.constants import NEW_SUFFIX, PAYLOAD_NAME_PREFIX
from ...version import REPO_URL

from ...messages import msg

from . import pending as _pending
from . import ports as _ports


def _log(log: _ports.Logger, message: str) -> None:
    if log:
        log(message)


def _fail(log: _ports.Logger, message: str) -> dict[str, Any]:
    """失败出口：**每条失败都必须落日志**（否则用户点重启没反应时无从查起）。"""
    _log(log, f"自更新：替换未执行 —— {message}")
    return {"ok": False, "message": message}


def select_payload(ports: _ports.Ports, config: Any, archive: str) -> Any:
    """② 选定载荷：显式给的优先，否则取 _update 里本形态最新那份。"""
    if archive:
        return Path(archive)
    candidates = _pending.update_candidates(ports, config)
    return candidates[0] if candidates else None


def check_stale(log: _ports.Logger, ports: _ports.Ports, config: Any,
                payload: Any) -> dict[str, Any] | None:
    """③ 过期校验：只有 exe 载荷能在这里严格核（zip 里的内容要解出来才知道）。"""
    if not str(payload).lower().endswith(".exe"):
        return None
    reason = _pending.payload_stale_reason(ports, config, payload, check_hash=True)
    if not reason:
        return None
    try:
        ports.files.unlink(payload)
    except OSError:
        pass
    result = _fail(log, f"已下载的更新包不是最新版（已清理过期文件）：{reason}")
    result["stale"] = True
    return result


def unpack_if_zip(log: _ports.Logger, ports: _ports.Ports,
                  payload: Any) -> tuple[Any, dict[str, Any] | None]:
    """④ zip 载荷先把里面的 exe 解出来；返回 (载荷, 失败结果或 None)。"""
    if not str(payload).lower().endswith(".zip"):
        return payload, None
    try:
        extracted = ports.payload.extract_exe(payload)
    except (zipfile.BadZipFile, OSError) as exc:
        return payload, _fail(log, f"解包失败：{exc}")
    if extracted is None:
        return payload, _fail(log, "更新包里没有 exe")
    return extracted, None


def write_copy(log: _ports.Logger, ports: _ports.Ports,
               payload: Any) -> tuple[Any, dict[str, Any] | None]:
    """⑤ 写待替换副本 <target>.new（rename 进位，绝不留下半截目标文件）。"""
    new_exe = Path(payload).with_name(PAYLOAD_NAME_PREFIX + ".exe" + NEW_SUFFIX)
    try:
        ports.files.copy(payload, new_exe)
    except OSError as exc:
        return new_exe, _fail(log, f"写入更新文件失败：{exc}")
    return new_exe, None


def write_script(log: _ports.Logger, ports: _ports.Ports,
                 new_exe: Any) -> tuple[Any, dict[str, Any] | None]:
    """⑥ 写 VBS：模板必须**纯 ASCII**（注释也不行），落盘必须 ASCII + CRLF + 无 BOM。"""
    script = Path(new_exe).with_suffix(".vbs")
    try:
        ports.script.ensure_ascii(ports.script.template())
    except UnicodeEncodeError as exc:
        return script, _fail(log, f"更新脚本模板含非 ASCII 字符（程序缺陷，请反馈）：{exc}")
    try:
        ports.script.write_script(ports.script.template(), script)
    except OSError as exc:
        return script, _fail(log, f"生成更新脚本失败：{exc}")
    return script, None


def start_script(log: _ports.Logger, ports: _ports.Ports, script: Any,
                 target: Any, new_exe: Any) -> dict[str, Any] | None:
    """⑦ 起脚本宿主（wscript 隐藏执行；三个路径走命令行参数，中文路径同样可用）。"""
    try:
        ports.runtime_env.spawn_script(script, [str(target), str(new_exe), Path(target).name],
                                       log=log)
    except OSError as exc:
        return _fail(log, f"启动更新脚本失败（wscript 没起来）：{exc}")
    return None


def record_applied(log: _ports.Logger, ports: _ports.Ports, config: Any, payload: Any) -> str:
    """⑧ 记下"这一份装过"（size / mtime / sha256）—— 判"装了没生效"的唯一依据。"""
    tag = _pending.pending_version(ports, config)
    try:
        sha = ports.payload.sha256(payload)
    except OSError:
        sha = ""
    ports.files.write_applied(config, payload, tag=tag, sha=sha, at=int(time.time()))
    return tag


def apply_update(ports: _ports.Ports, config: Any, *, archive: str = "",
                 log: _ports.Logger = None) -> dict[str, Any]:
    """把下载好的更新包替换到当前 exe（通过 VBS 在退出后完成）。顺序见模块头。"""
    # ① 打包运行检查
    if not ports.runtime_env.is_frozen():
        result = _fail(log, "当前是源码运行模式，不支持自动替换（改用 git pull 后重启）")
        result["repo"] = REPO_URL
        return result
    target = ports.runtime_env.executable_path()
    if target is None or not ports.files.is_file(target):
        return _fail(log, "找不到当前 exe 路径")

    # ② 选定载荷
    payload = select_payload(ports, config, archive)
    if payload is None or not ports.files.is_file(payload):
        return _fail(log, "没有找到已下载的更新包（_update 目录里没有 exe/zip）")

    # ③ 过期校验
    return _start_replacement(log, ports, config, payload, target)


def _start_replacement(log: _ports.Logger, ports: _ports.Ports, config: Any, payload: Any,
                      target: Any) -> dict[str, Any]:
    """③~⑧ 的收尾链：校验 -> 解包 -> 写副本 -> 写脚本 -> 起脚本 -> 记记录。"""
    stale = check_stale(log, ports, config, payload)
    if stale is not None:
        return stale
    payload, failed = unpack_if_zip(log, ports, payload)
    if failed is not None:
        return failed
    new_exe, failed = write_copy(log, ports, payload)
    if failed is not None:
        return failed
    script, failed = write_script(log, ports, new_exe)
    if failed is not None:
        return failed
    failed = start_script(log, ports, script, target, new_exe)
    if failed is not None:
        return failed
    tag = record_applied(log, ports, config, payload)
    _log(log, "更新脚本已启动，程序将退出并在 2 秒后自动重启为新版")
    return {
        "ok": True,
        "restart": True,
        "target": str(target),
        "new": str(new_exe),
        "script": str(script),
        "message": msg("appupdate.replacing",
                        tag=tag or msg("appupdate.new_version_fallback")),
    }