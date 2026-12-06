# SPDX-License-Identifier: AGPL-3.0-only
"""EndfieldModController desktop entry point."""
from __future__ import annotations

import atexit
import subprocess
import threading
import time
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

try:
    import webview  # type: ignore
except Exception:  # pragma: no cover
    webview = None

from . import edition
from .api import EndfieldModControllerApi
from .version import WINDOW_TITLE

def _resource_root() -> Path:
    """**只读资源**（web/ 等）的根目录。

    与 `config.PROJECT_ROOT`（用户数据根 = exe 所在目录）不同：打包后 `web/` 是被
    `--add-data` 解压到 PyInstaller 临时目录里的，所以这里要看 `sys._MEIPASS`。
    实现已收敛到 `config.resource_root()`（ReShade addon 的定位也用它）。
    """
    from .config import resource_root

    return resource_root()


WEB_DIR = _resource_root() / "web"


def _index_html() -> Path:
    """窗口要加载的页面：有 Vite 产物就用它，否则回退原生页面。

    ⚠️ 判据**不能**用额外的"接管标记"文件：`vite build` 的 `emptyOutDir` 会把 `web/dist/`
    整个清掉重建，标记文件每次构建都会消失（2026-10-02 踩到：程序静默退回旧界面，
    而旧前端里恰好有个我漏声明的变量，于是日志里报 `modDownloadFinished is not defined`）。
    现在只看产物在不在：构建失败 → dist 不存在 → 自动回退旧页面，依然是安全的。
    """
    dist = WEB_DIR / "dist" / "index.html"
    return dist if dist.is_file() else WEB_DIR / "index.html"


def _instance_root() -> Path:
    """本进程该用的**数据根**（防多开的锁就放它下面）。

    打包后 = `sys.executable` 所在目录（与全局口径一致：**数据根 = exe 旁边**）；
    源码运行时退回模块所在目录（保持开发/测试时的原行为）。
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


# ⚠️ PID 存活检查本身**不足以**判断"是不是我们的实例" —— Windows 会很快复用 PID，
# 而 PyInstaller onefile 每次启动都会创建**父子两个同名的** `EndfieldModController.exe`
# 进程，于是"锁里那个早就退出的 PID"极容易被本次启动的父/子进程复用 ⇒ 误判成
# 「已有实例在运行」⇒ 静默退出 ⇒ 用户看到的就是**双击、弹完 UAC、什么都没发生**。
# 2026-10-03 反馈者诊断包实证：`runtime\logs` 里连续四条
# 「已有实例在运行 → 本次启动静默退出（防多开）」，而他那个窗口其实早关了。
# 现在的判据是**三件套**：PID 活着 + 进程指纹（exe 路径 + 创建时间）对得上 +（或）屏幕上
# 真的有一个我们的窗口；三者都不成立才算陈旧锁，**直接接管**。
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_LOCK_NAME = ".mc.lock"
_TITLE_PREFIX = "EndfieldModController"


#: 锁这么老还没有窗口 ⇒ 视为"窗口关了、进程没退"的残骸（正常启动几秒内就会建窗）。
ZOMBIE_LOCK_AGE = 60.0


def _lock_age_seconds(lock: Path) -> float | None:
    """锁文件写了多久（锁是启动时写的 ⇒ 约等于这个实例已经存活多久）。"""
    try:
        return max(0.0, time.time() - lock.stat().st_mtime)
    except OSError:
        return None


def _taskkill_pid(pid: int) -> None:
    """结束一个**已确认是残骸**的实例进程（无窗口 + 锁很老）。失败静默。"""
    try:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(pid)],
            capture_output=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception:  # noqa: BLE001
        pass


def _log_reclaim(pid: int, age: float) -> None:
    try:
        from . import launcher
        from .config import AppConfig

        launcher._append_log(
            AppConfig.load(),
            f"上一个实例只关了窗口、进程还留着（PID {pid}，已 {int(age)} 秒没有窗口）"
            " → 已结束它并接管锁，本次正常启动",
        )
    except Exception:  # noqa: BLE001
        pass


def _lock_path() -> Path:
    """防多开的锁文件：`<数据根>/runtime/.mc.lock`。

    ⚠️ **数据根不能用无参 `AppConfig.load()`**（2026-10-03 踩到）：
    它读的是 `DEFAULT_CONFIG_PATH`（源码/插件所在位置），而用户实际运行的是**别处的 exe**
    （例如 modtest 下的那份 exe）。于是两个实例算出的锁位置不一致
    （一个写 modtest、一个写工作区），**互相看不见、谁都拦不住谁**，用户照样能开出两个、
    然后撞上 `WinError 5 拒绝访问 ... config.json.tmp-8668-4`。
    统一口径：**数据根 = exe 所在目录**（打包后取 `sys.executable`）。
    """
    lock_dir = _instance_root() / "runtime"
    lock_dir.mkdir(parents=True, exist_ok=True)
    return lock_dir / _LOCK_NAME


def _process_fingerprint(pid: int) -> str:
    """进程指纹 = `<exe 全路径小写>|<创建时间>`；取不到返回空串。

    **创建时间那一半是必须的**：光比 exe 路径挡不住"旧锁里的 PID 被复用给同一个 exe 的
    新进程"（onefile 的父/子进程都叫这个名字），一比创建时间就露馅了。
    """
    if os.name != "nt":
        return ""
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return ""
        try:
            size = ctypes.c_uint32(32768)
            buf = ctypes.create_unicode_buffer(size.value)
            kernel32.QueryFullProcessImageNameW.restype = ctypes.c_bool
            kernel32.QueryFullProcessImageNameW.argtypes = [
                ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32),
            ]
            ok = kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
            path = buf.value.lower() if ok else ""

            creation = wintypes.FILETIME()
            exit_t = wintypes.FILETIME()
            kernel_t = wintypes.FILETIME()
            user_t = wintypes.FILETIME()
            kernel32.GetProcessTimes.restype = ctypes.c_bool
            kernel32.GetProcessTimes.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME),
                ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME),
            ]
            has_time = bool(kernel32.GetProcessTimes(
                handle, ctypes.byref(creation), ctypes.byref(exit_t),
                ctypes.byref(kernel_t), ctypes.byref(user_t),
            ))
            started = ((creation.dwHighDateTime << 32) | creation.dwLowDateTime) if has_time else 0
            if not path and not started:
                return ""
            return f"{path}|{started}"
        finally:
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle(ctypes.c_void_p(handle))
    except Exception:  # noqa: BLE001
        return ""


def _pid_alive(pid: int) -> bool:
    """这个 PID 是不是还活着。"""
    if os.name == "nt":
        try:
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            # 声明类型：不声明的话 64 位下句柄会被截断（这个坑刚踩过）
            kernel32.OpenProcess.restype = ctypes.c_void_p
            kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_bool, ctypes.c_uint32]
            handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not handle:
                return False
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle(handle)
            return True
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _our_windows() -> list[int]:
    """屏幕上属于本程序的**可见窗口**（标题以 `EndfieldModController` 开头）。

    按标题前缀找而不是精确标题：标题里带版本号（`EndfieldModController v1.0.4`），
    前缀匹配连"旧版本实例"也能认出来 —— 这正是双击图标时该被拉到前面的那个窗口。
    """
    if os.name != "nt":
        return []
    try:
        import ctypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        found: list[int] = []
        proto = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def _visit(hwnd, _lparam):
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = int(user32.GetWindowTextLengthW(hwnd) or 0)
                if length <= 0:
                    return True
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value.startswith(_TITLE_PREFIX):
                    found.append(int(hwnd or 0))
            except Exception:  # noqa: BLE001
                pass
            return True

        callback = proto(_visit)
        user32.EnumWindows.argtypes = [proto, ctypes.c_void_p]
        user32.EnumWindows(callback, None)
        return found
    except Exception:  # noqa: BLE001
        return []


def _focus_our_window() -> bool:
    """把已经开着的那个窗口拉到最前面（双击图标 = 想看到它，而不是"没反应"）。"""
    try:
        import ctypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        for hwnd in _our_windows():
            try:
                user32.ShowWindow(ctypes.c_void_p(hwnd), 9)          # SW_RESTORE
                user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
                return True
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        pass
    return False


def _read_lock(lock: Path) -> dict:
    """读锁内容。兼容老格式（纯 PID 文本）—— 那种锁没有指纹，只能靠窗口兜底。"""
    try:
        raw = lock.read_text(encoding="utf-8").strip()
    except OSError:
        return {}
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except ValueError:
        pass
    try:
        return {"pid": int(raw), "legacy": True}
    except ValueError:
        return {}


def _release_lock() -> None:
    """退出前把锁还回去（**内容还是自己的 PID 才删**，别误删别人接管后的锁）。"""
    try:
        lock = _lock_path()
        if int(_read_lock(lock).get("pid") or 0) == os.getpid():
            lock.unlink()
    except Exception:  # noqa: BLE001
        pass


def _already_running() -> bool:
    """判断是否已经有控制器在跑（真的在跑：进程还是那个进程，或窗口还在）。

    ⚠️ 历史：2026-10-03 之前用命名互斥体（`CreateMutexW`），实测怎么都判不出来
    （ctypes 的 `get_last_error()` 在这条调用链上取不到可靠值），于是换成锁文件 + PID。
    现在在 PID 之上再补两道：**进程指纹**（exe 路径 + 创建时间，挡 PID 复用）与
    **窗口存在性**（挡"锁残留但进程早没了"），见文件上方那段注释。
    """
    try:
        lock = _lock_path()
        if lock.is_file():
            info = _read_lock(lock)
            pid = int(info.get("pid") or 0)
            if pid and pid == os.getpid():
                return False                  # 锁就是本进程写的 ⇒ 本进程是持有者
            if pid and _pid_alive(pid):
                recorded = str(info.get("fp") or "")
                current = _process_fingerprint(pid)
                same_process = bool(recorded and current and recorded == current)
                if _our_windows():
                    return True               # 屏幕上有窗口 ⇒ 真的还有一个实例
                if same_process:
                    # 进程对得上但**没有窗口**：两种可能 ——
                    #   ① 它刚启动、窗口还没建（正常，几秒内）⇒ 别动它；
                    #   ② 窗口已经关了、进程却没退（2026-11-29 用户实测「管理器启动不起来」：
                    #      日志是「已有实例在运行 → 本次启动退出」，而那个进程其实是残骸）。
                    # 用锁的年龄区分：锁是启动时写的，超过 ZOMBIE_LOCK_AGE 还没窗口 ⇒ 残骸。
                    age = _lock_age_seconds(lock)
                    if age is not None and age > ZOMBIE_LOCK_AGE:
                        _log_reclaim(pid, age)
                        _taskkill_pid(pid)
                        try:
                            lock.unlink()
                        except OSError:
                            pass
                        return False          # 接管这把锁
                    return True
                # 落到这里 = PID 活着，但**不是写这把锁的那个进程**（PID 被系统复用了），
                # 而且屏幕上也没有我们的窗口 ⇒ 陈旧锁，接管（"关掉再打开没反应"的根因）
            # 陈旧锁（进程早没了 / 内容坏了 / PID 被复用）⇒ 删掉后重新抢
            try:
                lock.unlink()
            except OSError:
                pass
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return True                       # 竞态：刚好被别人抢到了
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "pid": os.getpid(),
                "fp": _process_fingerprint(os.getpid()),
            }, ensure_ascii=False))
        return False
    except Exception:  # noqa: BLE001 - 判断失败一律当作"没有别的实例"，绝不因此起不来
        return False


def _warn_already_running() -> None:
    """已有实例在跑：**先把那个窗口拉到前台**，再写一行日志，然后安静退出。

    用户 2026-09-29 要求「重复启动不要弹窗，直接不启动就行」——这条不变；
    但**完全没有反馈**会让人以为程序坏了（2026-10-03 反馈：「关掉管理器，显示要管理员
    权限，然后就没反应了」）。现在能叫醒就叫醒（窗口跳到最前面），叫不醒才安静退出。
    """
    try:
        from . import launcher
        from .config import AppConfig

        focused = _focus_our_window()
        launcher._append_log(
            AppConfig.load(),
            "已有实例在运行 → 本次启动退出（防多开）"
            + ("，已把那个窗口调到最前面" if focused else "") ,
        )
    except Exception:  # noqa: BLE001
        pass


# 只清理**够老**的 `_MEI*` 残留：比这更年轻的，可能正是**另一个实例正在解压**的目录。
# 根因（2026-10-08 用户实测「双击第二次报 Traceback」）：onefile 每次启动都要先把自己解压到
# `%TEMP%\_MEIxxxxxx`（约 336 个文件、10 秒上下），而**解压发生在 Python 代码之前** ——
# 单实例锁那一刻还没写。于是第一个实例起来后跑本清理，把第二个实例**正在解压**的目录当垃圾
# 删掉；第二个实例接着就 `FileNotFoundError: …\_MEIxxxxxx\base_library.zip`
# （窗口标题 "Unhandled exception in script"）。5 分钟足够覆盖"解压 + 启动到写锁"整段窗口，
# 又不会让真正的残留长期堆积。
STALE_MEI_MIN_AGE_SECONDS = 300


def _cleanup_stale_mei_dirs(bases: list[str] | None = None, *,
                            min_age_seconds: float = STALE_MEI_MIN_AGE_SECONDS,
                            now: float | None = None) -> list[str]:
    """删掉 `%TEMP%` 下**上次没删掉**的 `_MEI*` 目录，返回被删掉的目录名。

    PyInstaller onefile 退出时会删自己的 `_MEIxxxxxx`；删不掉（子进程继承、杀软扫描等）
    就弹 `Failed to remove temporary directory` 并把目录留在 `%TEMP%` 里越积越多。
    这里在**下次启动时**补删：
    * 只认 `_MEI` 开头的目录（PyInstaller 的命名），别的一律不碰；
    * **跳过当前进程正在用的那个**（`sys._MEIPASS`）；
    * **跳过不够老的**（最后写入距今 < `min_age_seconds`）—— 那多半是**另一个实例
      正在解压/启动**的目录，删了它对方就会在 import 标准库时崩（见常量处的注释）；
    * 删不掉（正被别的进程用着）就**静默跳过**，下次启动再试 —— 绝不报错、绝不打扰用户。
    """
    import shutil
    import tempfile
    import time as _time

    current = str(getattr(sys, "_MEIPASS", "") or "")
    if not current:
        # 不是 onefile 跑起来的（源码方式启动 / 被别的宿主塞进来）：**没有"自己的"目录可比对**，
        # 谁在跑完全看不出来 —— 那就一个都别动。删错的话，正在运行的那个实例会**当场崩**
        # （它的 DLL/标准库就在被删的目录里），比启动时崩更糟。
        return []
    moment = _time.time() if now is None else now
    threshold = max(0.0, float(min_age_seconds))
    roots = bases if bases is not None else [
        tempfile.gettempdir(), os.environ.get("TEMP", ""), os.environ.get("TMP", ""),
    ]
    removed: list[str] = []
    for root in {r for r in roots if r}:
        try:
            entries = list(Path(root).glob("_MEI*"))
        except OSError:
            continue
        for item in entries:
            try:
                if not item.is_dir() or str(item) == current:
                    continue
                # 太新 ⇒ 极可能是"另一个实例刚解压到一半"，绝不能碰（2026-10-08 崩溃根因）
                if moment - item.stat().st_mtime < threshold:
                    continue
                shutil.rmtree(item)
                removed.append(item.name)
            except OSError:
                continue
    return removed


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # 启动时间线第一点（2026-11-05）：此处距**进程创建**的差值 = onefile 解压 + Python 引导。
    # 之后的点见 api.ui_ready() / api.get_state()，整行由 startup_trace.report_line() 汇总。
    try:
        from . import startup_trace

        startup_trace.mark("entry")
    except Exception:  # noqa: BLE001 —— 打点失败绝不能影响启动
        pass
    # ① 桌面启动 ⇒ 自动搬到 D 盘（回退 C 盘）、建桌面快捷方式、在那里重启（用户 2026-10-26 要求）。
    #    数据根就是 exe 所在目录，放桌面等于把 config.json / runtime / assets 全铺在桌面。
    #    必须赶在**抢单实例锁、建窗口之前**——搬成功了本进程就直接收工，桌面那份不再运行。
    try:
        from . import desktop_root as _desktop_root

        _moved = _desktop_root.relocate_if_needed()
        if _moved is not None and _moved.get("ok"):
            return 0
    except Exception:  # noqa: BLE001
        pass
    # ② 被搬过来的新实例：把桌面上那份旧 exe 收掉（用户 2026-10-26 追加要求）。
    #    后台线程带重试地删 —— 桌面那个进程此刻可能还没松手，绝不阻塞界面。
    try:
        from . import desktop_root as _desktop_root_cleanup

        _desktop_root_cleanup.schedule_source_cleanup()
    except Exception:  # noqa: BLE001
        pass
    # 防多开：工具自身也只允许一个实例（用户要求「防多开」）
    try:
        from .config import AppConfig

        if getattr(AppConfig.load(), "single_instance", True) and _already_running():
            if "--cli" in argv:
                print(json.dumps({"ok": False, "message": "另一个 EndfieldModController 实例正在运行"},
                                 ensure_ascii=False))
            else:
                _warn_already_running()
            return 1
    except Exception:  # noqa: BLE001
        pass

    # 抢到锁之后的任何正常退出都要还锁（`os._exit` 那条路已在下面显式调用）
    atexit.register(_release_lock)

    api = EndfieldModControllerApi()
    try:
        from . import startup_trace

        startup_trace.mark("api")
    except Exception:  # noqa: BLE001
        pass

    if "--cli" in argv:
        # 控制台默认是 GBK：`get_state` 里带 "⇒" 这类字符会让 print 直接抛 UnicodeEncodeError
        #（2026-10-26 实测：exe --cli 崩在 position 9833，一个箭头就把诊断命令干掉了）。
        # 诊断输出本来就是给人看的，切 UTF-8 + replace，宁可显示成"?"也别崩。
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
        print(json.dumps(api.get_state(), ensure_ascii=False, indent=2))
        _release_lock()
        return 0

    if webview is None:
        print("pywebview is not installed. Run: pip install -r requirements.txt")
        _release_lock()
        return 1

    # **清理 onefile 的环境变量残留**（2026-10-01 用户实测到弹窗
    # `Warning / Failed to remove temporary directory: …\Temp\_MEI0002b002`）：
    # onefile 的启动器会把 `_MEIxxxx` / `_PYI_*` 塞进环境，**我们启动的所有子进程都会继承**；
    # 子进程只要引用过那个临时目录，主进程退出时就删不掉它 —— 于是弹出上面那个 Warning。
    # 两件事一起做：
    # ① **从本进程环境里删掉这些键** → 之后启动的子进程不再继承（**一处修全部**，
    #    25 个 subprocess 调用点不用逐个改；自更新脚本另有一份显式 `env=` 清理做双保险）。
    #    Python 层找资源用的是 `sys._MEIPASS`，不依赖这两个环境变量，删除是安全的。
    # ② **清掉以前没删掉、堆在 %TEMP% 里的 `_MEI*` 目录**（不是当前进程在用的那个；删不掉就跳过）。
    try:
        from . import launcher as _launcher

        leaked = sorted(k for k in os.environ if k.upper().startswith(("_MEI", "_PYI")))
        for key in leaked:
            os.environ.pop(key, None)
        if leaked:
            _launcher._append_log(api.config, f"启动自检: 已清理 onefile 环境变量残留 {leaked}")
        stale = _cleanup_stale_mei_dirs()
        if stale:
            _launcher._append_log(
                api.config,
                f"启动自检: 清理了 {len(stale)} 个上次没删掉的 PyInstaller 临时目录（{', '.join(stale[:4])}…）",
            )
    except Exception:  # noqa: BLE001
        pass

    # 窗口的初始背景色：WebView2 初始化那 1~2 秒里窗口内容是空的，默认白色在深色
    # 主题下很刺眼，看起来也像"卡住了"（2026-10-01 实测：从零启动窗口先白屏，
    # 加载页因此几乎看不到）。按主题给底色，白屏期直接就是主题色。
    theme = str(getattr(api.config, "theme", "light") or "light")
    window_bg = "#eef2f7" if theme == "light" else "#0a0e13"

    # Lite 的窗口标题加「（轻量版）」后缀（`WINDOW_TITLE` 本身不动，Universal 照旧）。
    window_title = f"{WINDOW_TITLE}（轻量版）" if edition.is_lite() else WINDOW_TITLE
    window = webview.create_window(
        window_title,
        str(_index_html()),
        js_api=api,
        width=1180,
        height=800,
        min_size=(980, 680),
        background_color=window_bg,
        # 允许选中/复制文字（用户 2026-10-01 要求「日志框要允许复制」）。
        # pywebview 默认 text_select=False，会在 WebView2 层禁掉选择，CSS 压不住。
        text_select=True,
    )

    # ── 统一面板（外部覆盖层，2026-11-29）─────────────────────────────────────
    # 面板不再住在 ReShade 里；而且**不随管理器启动**（用户要求：「同一面板应该在游戏启动后
    # 再启动」，参考 Poser 那种"跟着游戏走"的形态）。这里只做待命：
    #   * 准备好 js_api 与宿主对象（此时**还没有窗口**）；
    #   * 真正的透明置顶窗口留到监督线程检测到终末地在跑再创建（见下面的 _overlay_supervisor），
    #     所以管理器先起来时屏幕上不会多一个窗口，也没有常驻的 WebView2 实例。
    overlay_window = None
    overlay_host_obj = None
    overlay_api_obj = None
    overlay_html = None
    overlay_state = {"window": None, "failed": False}
    overlay_stop = threading.Event()
    overlay_backend = str(getattr(api.config, "panel_backend", "overlay") or "overlay").strip().lower()
    if overlay_backend == "overlay" and bool(getattr(api.config, "panel_enabled", True)):
        try:
            from . import launcher as _overlay_log
            from . import overlay_api as _overlay_api
            from . import overlay_host as _overlay_host

            overlay_html = _overlay_host.overlay_html_path()
            if overlay_html.is_file():
                panel_hotkey = str(
                    getattr(api.config, "panel_hotkey", "") or _overlay_host.DEFAULT_HOTKEY
                )
                overlay_api_obj = _overlay_api.OverlayApi(
                    api,
                    hotkey=panel_hotkey,
                    scale=float(getattr(api.config, "panel_scale", 1.0) or 1.0),
                )
                def _save_panel_position(x: int, y: int) -> None:
                    """拖动结束把位置记住（下次呼出还在原处）。"""
                    try:
                        api.config.panel_x = int(x)
                        api.config.panel_y = int(y)
                        api.config.save()
                    except Exception:  # noqa: BLE001
                        pass

                overlay_host_obj = _overlay_host.OverlayHost(
                    None,   # 窗口等游戏起来再建（2026-11-29）
                    hotkey=panel_hotkey,
                    # 浅色面板在深色游戏画面上需要更实一点，否则透出来的画面会压过文字
                    alpha=(
                        _overlay_host._PANEL_ALPHA_LIGHT
                        if str(getattr(api.config, "theme", "light") or "light") == "light"
                        else _overlay_host._PANEL_ALPHA
                    ),
                    # 面板宽度按逻辑像素设计，显示时再乘显示器 DPI（见 overlay_host._dpi_scale）
                    scale=float(getattr(api.config, "panel_scale", 1.0) or 1.0),
                    log=lambda message: _overlay_log._append_log(api.config, message),
                    on_moved=_save_panel_position,
                )
                # 上次拖到的位置（0/0 = 还没拖过，按屏幕右侧自动摆放）
                overlay_host_obj.set_fixed_position(
                    int(getattr(api.config, "panel_x", 0) or 0),
                    int(getattr(api.config, "panel_y", 0) or 0),
                )
                overlay_api_obj.bind_host(overlay_host_obj)
            else:
                _overlay_log._append_log(
                    api.config, f"统一面板未构建（缺 {overlay_html}），本次不提供游戏内面板"
                )
        except Exception as exc:  # noqa: BLE001 - 面板不可用绝不能挡住主程序
            overlay_window = None
            overlay_host_obj = None
            overlay_api_obj = None
            try:
                from . import launcher as _overlay_log2

                _overlay_log2._append_log(api.config, f"统一面板初始化失败（忽略）：{exc}")
            except Exception:  # noqa: BLE001
                pass

    try:
        from . import startup_trace

        startup_trace.mark("window")
    except Exception:  # noqa: BLE001
        pass

    # ── 启动时清理过期的运行日志（2026-11-28 用户要求：「自动清理运行日志」）──
    #    开关 / 保留天数在 设置 → 通用 → 运行日志；只动 runtime\logs 下的文件。
    try:
        from . import diagnostics as _diag
        from . import launcher as _launcher_log

        cleaned = _diag.auto_clear_logs(api.config)
        if cleaned.get("removed"):
            _launcher_log._append_log(
                api.config,
                f"启动清理：删除 {len(cleaned['removed'])} 个超过 "
                f"{cleaned.get('kept_days')} 天的运行日志",
            )
    except Exception as exc:  # noqa: BLE001 —— 清理失败绝不能挡住启动
        try:
            from . import launcher as _launcher_log

            _launcher_log._append_log(api.config, f"WARN 启动清理旧日志失败（忽略）: {exc}")
        except Exception:  # noqa: BLE001
            pass

    # ── 本机无障碍 / 自动化通道（2026-11-17 用户要求：「能有个 api 或者命令行，
    #    允许 ai 操作 ui，比如切换页面，点击开关，滑动这种」）──────────────
    # 2026-11-28 用户要求「那个 api 接口要留个开关，默认关闭」⇒ 只有 ui_api_enabled=true
    # 才监听端口；端口 0 = 随机。只绑 127.0.0.1 + 随机 token（写进
    # runtime/_state/ui_api.json，`scripts/ui_ctl.py` 读它）。
    # 端口被占 / 起不来只写一条日志，**绝不能挡住用户开程序**。
    try:
        from . import launcher as _launcher_ui
        from . import ui_automation

        if bool(getattr(api.config, "ui_api_enabled", False)):
            ui_automation.start(
                api.config,
                log=lambda message: _launcher_ui._append_log(api.config, message),
                port=int(getattr(api.config, "ui_api_port", 0) or 0),
            )
        else:
            _launcher_ui._append_log(
                api.config,
                "本机 Web 服务（UI 自动化）未启用 —— 设置 → Web 服务 里可以打开",
            )
    except Exception as exc:  # noqa: BLE001
        try:
            from . import launcher as _launcher_ui

            _launcher_ui._append_log(api.config, f"WARN 无障碍通道没能启动（忽略）: {exc}")
        except Exception:  # noqa: BLE001
            pass

    # ⚠️⚠️ **关窗口不再做任何拦截**（2026-10-03 用户拍板：「**如果难搞就直接不要那个弹窗了**」）。
    #
    # 这个功能前后试了两版，**两版都会卡死**，所以按用户的话直接砍掉：
    #   ① 第一版：`closing` 返回 False 取消关闭 + `evaluate_js("window.mcAskExit()")`
    #      让前端弹确认框。实测「点了关闭没反应、也没弹窗」——因为前端当时**根本没定义**
    #      `window.mcAskExit`（后端一直在等一个不存在的回调）。
    #   ② 第二版：补上前端弹窗 + 后端超时放行。实测**仍然卡死** ——
    #      `closing` 一旦返回 False，pywebview 就进入收尾流程，此刻前端再
    #      `await call("confirm_exit")`，桥可能已经断了、永远等不到返回，
    #      而窗口又处在"被拒绝关闭"的状态。
    # 结论：**在 pywebview 的 `closing` 里做异步交互本身就不稳**。
    # 代价说明：下载中关窗口**不再提示**（已下载的部分会保留，下次从断点继续），
    # 换来的是**任何时候都关得掉**——这个取舍是用户定的。
    #
    # （保留 `active_download_count` / `confirm_exit` 等能力，将来若要用原生
    #  `MessageBoxW` 同步弹框可以接上；本次不接，见 app.py 里的 `_ask_native` 注释。）
    def _on_closing():
        # ⚠️⚠️ 2026-11-29 用户实测「管理器启动不起来」的根因就在这里：
        #   面板窗口（hidden）还活着时关主窗口，pywebview 的 GUI 循环**不会退出**
        #   ⇒ 进程留在后台、继续持有 `.mc.lock` ⇒ 下一次启动被防多开挡掉
        #   （日志原文：`已有实例在运行 → 本次启动退出（防多开）`，用户看到的就是"点了没反应"）。
        #   所以关主窗口这一下，必须先把面板窗口销毁、把监督线程停掉。
        try:
            overlay_stop.set()
        except Exception:  # noqa: BLE001
            pass
        try:
            panel_window = overlay_state.get("window")
            if panel_window is not None:
                panel_window.destroy()
                overlay_state["window"] = None
        except Exception:  # noqa: BLE001
            pass
        try:
            if overlay_host_obj is not None:
                overlay_host_obj.stop()
        except Exception:  # noqa: BLE001
            pass
        # ⚠️ pywebview 的语义（event.py `Event.set()`）：`return len(false_values) != 0`
        #   ⇒ **回调返回 False 才表示"取消关闭"**；返回 True / 不返回 = 允许关闭。
        #   所以这里必须返回 True（2026-11-29 一度改成 False，反而把 × 变成了"点了没反应"）。
        return True

    try:
        events = getattr(window, "events", None)
        if events is not None and hasattr(events, "closing"):
            events.closing += _on_closing
    except Exception:  # noqa: BLE001
        pass
    def _overlay_create() -> bool:
        """终末地起来后再创建覆盖层窗口（只建一次），建完绑句柄 + 注册热键。"""
        if overlay_state["window"] is not None:
            return True
        try:
            from . import launcher as _overlay_log
            from . import overlay_host as _overlay_host

            window = webview.create_window(
                "统一面板",
                str(overlay_html),
                js_api=overlay_api_obj,
                width=384,
                height=700,
                frameless=True,
                on_top=True,
                transparent=True,
                focus=False,
                resizable=False,
                easy_drag=False,
                hidden=True,
                text_select=False,
            )
            overlay_state["window"] = window
            overlay_host_obj.attach(window)
            info = overlay_host_obj.bind()
            if not info.get("ok"):
                _overlay_log._append_log(
                    api.config, f"统一面板窗口不可用：{info.get('error')}"
                )
                return False
            overlay_host_obj.start_hotkey()
            # 2026-11-29 用户要求「进游戏应该默认显示」：建窗/绑好后**直接显示**一次，
            # 不用先按热键；之后热键仍然是显示↔隐藏的切换。
            try:
                overlay_host_obj.show()
            except Exception as exc:  # noqa: BLE001
                _overlay_log._append_log(api.config, f"统一面板首次显示失败（忽略）：{exc}")
            _overlay_log._append_log(
                api.config,
                f"统一面板已随游戏启动（{getattr(api.config, 'panel_hotkey', '') or _overlay_host.DEFAULT_HOTKEY} 呼出）",
            )
            return True
        except Exception as exc:  # noqa: BLE001
            try:
                from . import launcher as _overlay_log2

                _overlay_log2._append_log(api.config, f"统一面板创建失败（忽略）：{exc}")
            except Exception:  # noqa: BLE001
                pass
            return False

    def _overlay_supervisor() -> None:
        """等游戏启动 + **门禁通过** → 建面板；游戏退出 → 收起。

        用户要求：「同一面板应该在游戏启动后再启动」——管理器先起来时**不该**在屏幕上
        多一个窗口/WebView2 实例；终末地一启动，面板才创建（隐藏待命），热键同时可用。
        轮询 2 秒一次（`game_running` 是枚举窗口，开销小）。

        ⚠️ 只"进程出现"还不够（用户 2026-11-29：「学一下 poser，现在统一管理器出现太早了」）：
        Poser 要找到 GameAssembly 且 runtime ready（约 9 秒）才起 GUI —— 我们也一样，
        **游戏连续运行够 `OVERLAY_READY_DELAY` 秒**才建窗；加载界面阶段按热键不会有反应。

        ⚠️ 只"够久"也还不够（用户 2026-12-04：「现在 emc 只要启动后看到有终末地，不管有没有
        注入 xxmi、是不是 emc 启动的，就直接开统一管理器」）：**手动双击游戏**、或者 XXMI 没注入
        成功时，面板切档和发 F10 全是空转。所以还要过 `overlay_host.evaluate_overlay_gate`：
        必须有本次「一键启动」记录 + XXMI 在跑 + 进程里真注入了 d3d11.dll 才建窗。
        """
        from . import launcher as _gate_launcher
        from . import overlay_host as _ovh

        def _note(message: str) -> None:
            try:
                _gate_launcher._append_log(api.config, "统一面板：" + message)
            except Exception:  # noqa: BLE001 - 记日志失败不能挡监督线程
                pass

        running_since = 0.0
        gate_reason = ""            # 上一次的门禁理由（只在变化时写日志，避免每 2 秒刷一条）
        # ★ 2026-12-06：门禁的两条证据都改成「**本次启动期间见过就算**」——
        #   XXMI 拉起游戏后会自己退出；注入也在游戏早期的才能顺利采到模块。
        xxmi_seen = False
        injected_seen = False
        last_gate_check = 0.0       # 门禁节流：枚举模块 + tasklist 不该每 2 秒都做一次
        gate_interval = 5.0
        while not overlay_stop.is_set():
            running = False
            pids: list[int] = []
            try:
                state = api.game_running()
                running = bool(state.get("running"))
                pids = [int(pid) for pid in (state.get("pids") or [])]
            except Exception:  # noqa: BLE001
                running = False
                pids = []
            now = time.monotonic()
            if running and not running_since:
                running_since = now
            elif not running:
                running_since = 0.0
                gate_reason = ""
                xxmi_seen = False
                injected_seen = False
                try:
                    from . import watchsample as _watchsample

                    _watchsample.forget_process()   # pid 会复用，游戏退出就清证据
                except Exception:  # noqa: BLE001
                    pass
            ready = running and _ovh.overlay_ready(running_since, now)
            if ready and overlay_state["window"] is None and not overlay_state["failed"]:
                if (now - last_gate_check) >= gate_interval:
                    last_gate_check = now
                    if any(_ovh.injected_in_process(pid) for pid in pids):
                        injected_seen = True
                    if not xxmi_seen:
                        # 先看「这一趟拉起过 XXMI」的记录；再兜底轮询进程（XXMI 可能还没退出）。
                        if float(getattr(api, "_xxmi_launched_at", 0.0) or 0.0) > 0.0:
                            xxmi_seen = True
                        else:
                            try:
                                xxmi_seen = bool(_gate_launcher.xxmi_process_running(api.config))
                            except Exception:  # noqa: BLE001
                                xxmi_seen = False
                    decision = _ovh.evaluate_overlay_gate(
                        running=running,
                        running_since=running_since,
                        now=now,
                        launch_intent_at=float(getattr(api, "_launch_intent_at", 0.0) or 0.0),
                        xxmi_seen=xxmi_seen,
                        injected=injected_seen,
                    )
                    reason = str(decision.get("reason") or "")
                    if decision.get("show"):
                        gate_reason = ""
                        if not _overlay_create():
                            overlay_state["failed"] = True
                    elif reason != gate_reason:
                        gate_reason = reason
                        _note("本次不显示面板 —— " + reason)
            elif not running and overlay_state["window"] is not None:
                try:
                    overlay_host_obj.hide()
                except Exception:  # noqa: BLE001
                    pass
            overlay_stop.wait(2.0)

    def _overlay_ready() -> None:
        """GUI 就绪：**不建窗**，只起监督线程等游戏起来。

        窗口要等游戏运行时才创建（`_overlay_create`），这是 2026-11-29 用户要求
        「同一面板应该在游戏启动后再启动」的落点。
        """
        if overlay_host_obj is None:
            return
        try:
            from . import launcher as _overlay_log

            _overlay_log._append_log(
                api.config,
                "统一面板待命：只有从管理器启动、且 XXMI 注入生效后才创建（游戏内按热键呼出）",
            )
        except Exception:  # noqa: BLE001
            pass
        threading.Thread(
            target=_overlay_supervisor, name="mc-overlay-supervisor", daemon=True
        ).start()

    if overlay_host_obj is not None:
        webview.start(_overlay_ready)
    else:
        webview.start()
    # 关闭窗口后必须真的退出：后台还可能有下载/监控类工作线程，
    # 用 os._exit 兜底，避免 pythonw 变成关不掉的僵尸进程（占着端口）。
    try:
        from . import ui_automation

        ui_automation.stop()
    except Exception:  # noqa: BLE001
        pass
    try:
        # 先叫停监督线程（否则它可能在退出途中又去建窗）
        overlay_stop.set()
        if overlay_host_obj is not None:
            overlay_host_obj.stop()
        if overlay_api_obj is not None:
            overlay_api_obj.shutdown()
    except Exception:  # noqa: BLE001
        pass
    try:
        api.shutdown()
    except Exception:  # noqa: BLE001
        pass
    # **先把防多开的锁还回去**：`os._exit` 会跳过 atexit/finally，锁就成了"残留锁"，
    # 下一次启动只能靠 PID/指纹去猜（2026-10-03 反馈者那四条"已有实例在运行"就是这么来的）。
    _release_lock()
    os._exit(0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
