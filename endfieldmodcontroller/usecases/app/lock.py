# SPDX-License-Identifier: AGPL-3.0-only
"""单实例锁：**判定**有没有另一个实例真的在跑，以及在什么情况下接管它的锁。

    usecases/app/lock.py      本文件：算不算"已有实例"（三条判据）
            ↓ 只依赖
    usecases/app/ports.py     端口（读锁 / 指纹 / PID / 窗口 / 结束进程）
            ↑ 实现
    adapters/app_ports.py     薄转发到 shell/single_instance.py（经门面同名转发）

⚠️ 本文件不 import os / ctypes / subprocess：`os.getpid` 这类原语走 `ports.instance`。
"""
from __future__ import annotations

from . import ports as _ports

# ⚠️ PID 存活检查本身**不足以**判断"是不是我们的实例" —— Windows 会很快复用 PID，
# 而 PyInstaller onefile 每次启动都会创建**父子两个同名的** `EndfieldModController.exe`
# 进程，于是"锁里那个早就退出的 PID"极容易被本次启动的父/子进程复用 ⇒ 误判成
# 「已有实例在运行」⇒ 静默退出 ⇒ 用户看到的就是**双击、弹完 UAC、什么都没发生**。
# 2026-10-03 反馈者诊断包实证：`runtime\logs` 里连续四条
# 「已有实例在运行 → 本次启动静默退出（防多开）」，而他那个窗口其实早关了。
# 现在的判据是**三件套**：PID 活着 + 进程指纹（exe 路径 + 创建时间）对得上 +（或）屏幕上
# 真的有一个我们的窗口；三者都不成立才算陈旧锁，**直接接管**。
#: 锁这么老还没有窗口 ⇒ 视为"窗口关了、进程没退"的残骸（正常启动几秒内就会建窗）。
ZOMBIE_LOCK_AGE = 60.0


def already_running(ports: _ports.Ports) -> bool:
    """判断是否已经有控制器在跑（真的在跑：进程还是那个进程，或窗口还在）。

    ⚠️ 历史：2026-10-03 之前用命名互斥体（`CreateMutexW`），实测怎么都判不出来
    （ctypes 的 `get_last_error()` 在这条调用链上取不到可靠值），于是换成锁文件 + PID。
    现在在 PID 之上再补两道：**进程指纹**（exe 路径 + 创建时间，挡 PID 复用）与
    **窗口存在性**（挡"锁残留但进程早没了"），见文件上方那段注释。
    """
    try:
        lock = ports.paths.lock_path()
        if ports.instance.exists(lock):
            info = ports.instance.read_lock(lock)
            pid = int(info.get("pid") or 0)
            if pid and pid == ports.instance.current_pid():
                return False                  # 锁就是本进程写的 ⇒ 本进程是持有者
            if pid and ports.instance.pid_alive(pid):
                recorded = str(info.get("fp") or "")
                current = ports.instance.process_fingerprint(pid)
                same_process = bool(recorded and current and recorded == current)
                if ports.instance.our_windows():
                    return True               # 屏幕上有窗口 ⇒ 真的还有一个实例
                if same_process:
                    # 进程对得上但**没有窗口**：两种可能 ——
                    #   ① 它刚启动、窗口还没建（正常，几秒内）⇒ 别动它；
                    #   ② 窗口已经关了、进程却没退（2026-11-29 用户实测「管理器启动不起来」：
                    #      日志是「已有实例在运行 → 本次启动退出」，而那个进程其实是残骸）。
                    # 用锁的年龄区分：锁是启动时写的，超过 ZOMBIE_LOCK_AGE 还没窗口 ⇒ 残骸。
                    age = ports.instance.lock_age_seconds(lock)
                    if age is not None and age > ZOMBIE_LOCK_AGE:
                        ports.logs.reclaim_notice(pid, age)
                        ports.instance.taskkill(pid)
                        ports.instance.unlink(lock)
                        return False          # 接管这把锁
                    return True
                # 落到这里 = PID 活着，但**不是写这把锁的那个进程**（PID 被系统复用了），
                # 而且屏幕上也没有我们的窗口 ⇒ 陈旧锁，接管（"关掉再打开没反应"的根因）
            # 陈旧锁（进程早没了 / 内容坏了 / PID 被复用）⇒ 删掉后重新抢
            ports.instance.unlink(lock)
        # 锁文件不在当前数据根时仍查可见窗口：例如新版 exe 在桌面因旧实例占用搬家失败、
        # 退回桌面根启动时，这里能挡住第二份实例把数据铺满桌面。
        if ports.instance.our_windows():
            return True
        if not ports.instance.write_lock(lock):
            return True                       # 竞态：刚好被别人抢到了
        return False
    except Exception:  # noqa: BLE001 - 判断失败一律当作"没有别的实例"，绝不因此起不来
        return False


def release(ports: _ports.Ports) -> None:
    """退出前把锁还回去（**内容还是自己的 PID 才删**，别误删别人接管后的锁）。"""
    try:
        lock = ports.paths.lock_path()
        if int(ports.instance.read_lock(lock).get("pid") or 0) == ports.instance.current_pid():
            ports.instance.unlink(lock)
    except Exception:  # noqa: BLE001
        pass


def warn_already_running(ports: _ports.Ports) -> None:
    """已有实例在跑：**先把那个窗口拉到前台**，再写一行日志，然后安静退出。

    用户 2026-09-29 要求「重复启动不要弹窗，直接不启动就行」——这条不变；
    但**完全没有反馈**会让人以为程序坏了（2026-10-03 反馈：「关掉管理器，显示要管理员
    权限，然后就没反应了」）。现在能叫醒就叫醒（窗口跳到最前面），叫不醒才安静退出。
    """
    try:
        focused = ports.instance.focus_window()
        ports.logs.append(
            ports.config.load(),
            "已有实例在运行 → 本次启动退出（防多开）"
            + ("，已把那个窗口调到最前面" if focused else ""),
        )
    except Exception:  # noqa: BLE001
        pass


def reclaim_notice(ports: _ports.Ports, pid: int, age: float) -> None:
    """接管残骸后写一行说明（`already_running` 判成残骸时调它）。"""
    try:
        ports.logs.append(
            ports.config.load(),
            f"上一个实例只关了窗口、进程还留着（PID {pid}，已 {int(age)} 秒没有窗口）"
            " → 已结束它并接管锁，本次正常启动",
        )
    except Exception:  # noqa: BLE001
        pass
