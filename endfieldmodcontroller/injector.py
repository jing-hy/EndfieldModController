# SPDX-License-Identifier: AGPL-3.0-only
"""Minimal Windows DLL injector used as a ReShade fallback.

This is intentionally small and only used when the user selects external
injection.  It does not modify the game directory; it loads ReShade into the
already-running game process.

2026-10-01 修：所有 Win32 调用改为显式声明 argtypes/restype。此前一律用
`ctypes.windll.kernel32` 且不声明签名，ctypes 会按 `c_int` 解释返回值 —— 64 位下
`VirtualAllocEx` 的远程地址与 `GetProcAddress` 的模块地址通常远大于 2³¹，会被
截断成负数/0，随后 WriteProcessMemory / CreateRemoteThread 用错地址，
注入必然失败，而报错还会误导成 "timed out waiting for …"。
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import threading
import time
from pathlib import Path


PROCESS_ALL_ACCESS = 0x1F0FFF
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
PAGE_READWRITE = 0x04
INFINITE = 0xFFFFFFFF
TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
MEM_RELEASE = 0x8000
MAX_MODULE_NAME32 = 255
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x00000102


class InjectorError(RuntimeError):
    pass


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wt.DWORD),
        ("szExeFile", wt.WCHAR * 260),
    ]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("th32ModuleID", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("GlblcntUsage", wt.DWORD),
        ("ProccntUsage", wt.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wt.DWORD),
        ("hModule", wt.HMODULE),
        ("szModule", wt.WCHAR * (MAX_MODULE_NAME32 + 1)),
        ("szExePath", wt.WCHAR * 260),
    ]


_KERNEL32 = None
_KERNEL32_LOCK = threading.Lock()


def _kernel32():
    """带正确签名的 kernel32（不声明就会截断 64 位句柄与地址）。

    ⚠️ 线程安全（2026-12-14 现场）：调用方不只注入线程，UI/状态查询也会并发进来。
    以前锁外面建实例、里面再用全局标记决定要不要绑 Module32FirstW/NextW 的 argtypes ——
    两个线程同时首次进来时，后建的那个实例会被跳过绑定；等反作弊让快照返回
    INVALID_HANDLE_VALUE（2⁶⁴-1）时，这个巨大句柄传给未声明签名的函数就会抛
    `argument 1: OverflowError: int too long to convert`。所以：整段初始化加锁，且每次建
    实例都完整绑定签名。"""
    global _KERNEL32
    if _KERNEL32 is not None:
        return _KERNEL32
    with _KERNEL32_LOCK:
        if _KERNEL32 is not None:
            return _KERNEL32
        lib = ctypes.WinDLL("kernel32", use_last_error=True)
        lib.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
        lib.CreateToolhelp32Snapshot.restype = wt.HANDLE
        lib.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        lib.Process32FirstW.restype = wt.BOOL
        lib.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        lib.Process32NextW.restype = wt.BOOL
        lib.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
        lib.OpenProcess.restype = wt.HANDLE
        lib.CloseHandle.argtypes = [wt.HANDLE]
        lib.CloseHandle.restype = wt.BOOL
        lib.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
        lib.VirtualAllocEx.restype = ctypes.c_void_p
        lib.VirtualFreeEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD]
        lib.VirtualFreeEx.restype = wt.BOOL
        lib.WriteProcessMemory.argtypes = [
            wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        lib.WriteProcessMemory.restype = wt.BOOL
        lib.GetModuleHandleW.argtypes = [wt.LPCWSTR]
        lib.GetModuleHandleW.restype = wt.HMODULE
        lib.GetProcAddress.argtypes = [wt.HMODULE, wt.LPCSTR]
        lib.GetProcAddress.restype = ctypes.c_void_p
        lib.CreateRemoteThread.argtypes = [
            wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p,
            ctypes.c_void_p, wt.DWORD, ctypes.c_void_p,
        ]
        lib.CreateRemoteThread.restype = wt.HANDLE
        lib.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
        lib.WaitForSingleObject.restype = wt.DWORD
        lib.GetExitCodeThread.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
        lib.GetExitCodeThread.restype = wt.BOOL
        _bind_module_snapshot(lib)
        _KERNEL32 = lib
        return lib


def _bind_module_snapshot(lib) -> None:
    """绑定模块快照三项（`list_loaded_modules` 用；与进程快照同一套签名纪律）。

    每次都绑到传入的实例上，不再用全局标记跳过 —— 每个 WinDLL 实例的 argtypes
    是各自独立的（见上面 `_kernel32` 的说明）。"""
    lib.Module32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
    lib.Module32FirstW.restype = wt.BOOL
    lib.Module32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
    lib.Module32NextW.restype = wt.BOOL


def is_windows() -> bool:
    return hasattr(ctypes, "windll")


def _invalid_handle(handle: object) -> bool:
    """ctypes 把 INVALID_HANDLE_VALUE 还原成无符号 2⁶⁴-1（不是 -1），两边都要认。"""
    if not handle:
        return True
    return int(handle) in (-1, 0xFFFFFFFFFFFFFFFF)


def process_alive(pid: int) -> bool:
    """这个 pid 现在还在不在（**只问存在性，不枚举模块、不读内存**）。

    为什么单独一个函数（2026-12-13 现场）：枚举模块要 `PROCESS_QUERY_INFORMATION | PROCESS_VM_READ`，
    拿不到句柄时返回空表；进程已经被 ACE 结束 / 被反作弊抹掉时同样是空表 —— 只看得见
    "等不到 GameAssembly.dll"。两件事的下一步完全不同：进程没了就该如实写"启动阶段被结束"，
    句柄不够才该提示以管理员运行。模块枚举与乳摇注入都靠它把这两件事分开。
    """
    if not is_windows():
        return False
    kernel32 = _kernel32()
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, int(pid))
    if not handle:
        return False
    try:
        return int(kernel32.WaitForSingleObject(handle, 0)) == WAIT_TIMEOUT
    finally:
        kernel32.CloseHandle(handle)


def find_process_id(process_name: str) -> int:
    if not is_windows():
        raise InjectorError("DLL injection is only supported on Windows")
    kernel32 = _kernel32()
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if _invalid_handle(snapshot):
        raise InjectorError("CreateToolhelp32Snapshot failed")
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            return 0
        target = process_name.lower()
        while True:
            if entry.szExeFile.lower() == target:
                return int(entry.th32ProcessID)
            if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                return 0
    finally:
        kernel32.CloseHandle(snapshot)


def list_loaded_modules_ex(pid: int) -> tuple[list[str], bool]:
    """枚举目标进程的模块，并且**区分"读不到"与"真的没有"**：返回 `(名字, 是否读到)`。

    为什么必须分开（2026-12-13 现场，同一台机器上的实测）：

    * 游戏刚起来的 6 秒内模块枚举正常（41 个）；
    * 之后 **Toolhelp 与 psapi 同时返回空**，一直持续到游戏退出
      （`watch-samples.jsonl` 里 `modules_ok=false` 连了几万行）—— 反作弊接管了进程查询。

    调用方（等 IL2CPP、注入时间线、面板门禁）**绝不能**把"读不到"当成"模块不存在"，
    否则会得出"等不到 GameAssembly.dll""XXMI 没注入"这类与事实相反的结论。
    """
    if not is_windows():
        return ([], False)
    kernel32 = _kernel32()
    _bind_module_snapshot(kernel32)
    snapshot = kernel32.CreateToolhelp32Snapshot(
        wt.DWORD(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32), wt.DWORD(int(pid)))
    if _invalid_handle(snapshot):
        return ([], False)
    names: list[str] = []
    try:
        entry = MODULEENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        if not kernel32.Module32FirstW(snapshot, ctypes.byref(entry)):
            return ([], False)
        while True:
            if entry.szModule:
                names.append(str(entry.szModule))
            if not kernel32.Module32NextW(snapshot, ctypes.byref(entry)):
                break
    finally:
        kernel32.CloseHandle(snapshot)
    return (names, True)


def list_loaded_modules(pid: int) -> list[str]:
    """枚举**目标进程**里已加载模块的文件名（只读，不改既有注入行为）。

    为什么需要：乳摇（sbm.dll）是 IL2CPP 插件，必须等进程里出现 `GameAssembly.dll`
    之后才能注入（否则插件解析不到 il2cpp 符号会 DISABLED_SAFE 且不重试）；注入前还要
    判"进程里是不是已经有 sbm.dll"来跳过重复注入。

    只想要"读到了什么"的调用方用它；**要区分"读不到"的调用方用 `list_loaded_modules_ex`**
    （这个薄包装读不到时同样给空列表）。
    """
    return list_loaded_modules_ex(pid)[0]


def inject_dll(pid: int, dll_path: Path) -> None:
    if not is_windows():
        raise InjectorError("DLL injection is only supported on Windows")
    dll_path = dll_path.resolve()
    if not dll_path.is_file():
        raise InjectorError(f"ReShade DLL not found: {dll_path}")

    kernel32 = _kernel32()
    process = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if not process:
        raise InjectorError(f"OpenProcess failed for pid {pid} (try running as administrator)")

    try:
        path_bytes = (str(dll_path) + "\0").encode("utf-16-le")
        size = len(path_bytes)
        remote = kernel32.VirtualAllocEx(process, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
        if not remote:
            raise InjectorError("VirtualAllocEx failed")
        try:
            written = ctypes.c_size_t(0)
            buffer = ctypes.create_string_buffer(path_bytes, size)
            if not kernel32.WriteProcessMemory(process, remote, buffer, size, ctypes.byref(written)):
                raise InjectorError("WriteProcessMemory failed")
            load_library = kernel32.GetProcAddress(
                kernel32.GetModuleHandleW("kernel32.dll"), b"LoadLibraryW")
            if not load_library:
                raise InjectorError("GetProcAddress(LoadLibraryW) failed")
            thread = kernel32.CreateRemoteThread(process, None, 0, load_library, remote, 0, None)
            if not thread:
                raise InjectorError("CreateRemoteThread failed")
            try:
                kernel32.WaitForSingleObject(thread, INFINITE)
                # LoadLibraryW 的返回值就是线程退出码：0 = 加载失败（位数不匹配 /
                # 依赖缺失 / 路径不可达）。原先从不检查，失败也报成功（2026-10-01 修）。
                exit_code = wt.DWORD(0)
                if kernel32.GetExitCodeThread(thread, ctypes.byref(exit_code)) and exit_code.value == 0:
                    raise InjectorError(
                        f"LoadLibraryW 在目标进程里返回 0（{dll_path.name} 加载失败："
                        "位数不匹配、依赖缺失或路径不可达）")
            finally:
                kernel32.CloseHandle(thread)
        finally:
            kernel32.VirtualFreeEx(process, remote, 0, MEM_RELEASE)
    finally:
        kernel32.CloseHandle(process)


def wait_and_inject(process_name: str, dll_path: Path, timeout: float = 60.0, interval: float = 0.5) -> int:
    deadline = time.time() + timeout
    last_error = ""
    while time.time() < deadline:
        try:
            pid = find_process_id(process_name)
            if pid:
                inject_dll(pid, dll_path)
                return pid
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
        time.sleep(interval)
    raise InjectorError(f"timed out waiting for {process_name}: {last_error}")
