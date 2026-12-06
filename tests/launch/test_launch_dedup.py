# SPDX-License-Identifier: AGPL-3.0-only
"""「点一次启动却拉起多个 XXMI」的回归测试（2026-10-06）。

**实测现场**（用户原话：「为什么点一下启动拉起了 4 个 efmi」）：
日志里连着四条 `launch command: [...\\XXMI Launcher.exe]`（07:54:58 / 07:55:01 /
07:55:06 / 07:55:10），任务管理器里 4 个 `XXMI Launcher`，每个各挂一套 EFMI。
而**进程监视器那一步是防重的** —— 紧随其后就是「进程监视已在运行，跳过重复启动」。
⇒ 唯独"**真正拉起进程**"这一步没有防重：判据放错了层。

**两道闸，缺一不可**：
① `launcher.launch()`：拉起**之前**先 `xxmi_process_running()`，已在跑就不再拉
   —— 这是根本防线（不管请求从哪来、来几次，系统里只会有一个 XXMI）；
② `api.launch()` / `api.launch_game()`：**非阻塞**入口锁，重复请求直接回
   `duplicate=True` —— 不排队（排队会让"点几次启动几次"），也不干等。

**要守住的性质**：判据必须在**执行动作之前**、且在**同一个函数里**（不是散在别处）。
"""
from __future__ import annotations

import inspect
import re

from endfieldmodcontroller import api, launcher


def test_spawn_is_guarded_by_running_check():
    """★ 拉起 XXMI 之前必须检查已有实例，且顺序不能反。

    ⚠️ 守护对象是**真正写顺序的那一份实现**（`usecases/bootstrap.launch`）：
    `launcher.launch` 已经缩成组合根，扫它等于什么都没钉住。
    """
    from endfieldmodcontroller.usecases import bootstrap as bootstrap_uc

    src = inspect.getsource(bootstrap_uc.launch)
    # ⚠️ 判据要**精确到那一句 `if`** —— 只查"函数名有没有出现"会假绿
    #    （反向验证 S 第一次就是这么没红的）。经端口调用，所以允许 `ports.processes.` 前缀。
    match = re.search(r"if\s+[\w.]*xxmi_process_running\(config\):", src)
    assert match, "没有检查已有实例 ⇒ 会多开"
    guard = match.start()
    spawn = src.index("spawn(config, command")
    assert guard < spawn, "检查必须排在真正拉起之前（顺序反了等于没防）"
    assert "xxmi_already_running" in src, "命中时要留下可辨认的结果标记"
    assert "已在运行" in src, "命中时要写一条能读懂的日志"
