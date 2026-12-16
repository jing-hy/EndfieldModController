// SPDX-License-Identifier: AGPL-3.0-only
// 乳摇（SecondaryMotion）进程内桥：由 XXMI 注入库在游戏进程启动时注入（反作弊接管前），
// 在自己的线程里等 IL2CPP 就绪（GameAssembly.dll 已加载且本进程出现可见窗口），
// 再在进程内 LoadLibrary <plugin>\sbm.dll。
// 为什么不能直接列 sbm.dll 进注入库：它是 IL2CPP 插件，太早加载会自判 DISABLED_SAFE 且不重试；
// 为什么不能等游戏起来再从外面远程线程注入：反作弊接管后 VirtualAllocEx 会被拒绝。
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>

static char g_dir[MAX_PATH];
static char g_log[MAX_PATH];
static CRITICAL_SECTION g_cs;

static void blog(const char *fmt, ...) {
    char msg[1024];
    char line[1200];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    SYSTEMTIME st;
    GetLocalTime(&st);
    snprintf(line, sizeof(line), "[%02d:%02d:%02d.%03d] %s",
             st.wHour, st.wMinute, st.wSecond, st.wMilliseconds, msg);
    EnterCriticalSection(&g_cs);
    FILE *f = fopen(g_log, "a");
    if (f) { fputs(line, f); fputc(10, f); fclose(f); }
    LeaveCriticalSection(&g_cs);
}

static BOOL CALLBACK visible_window_proc(HWND hwnd, LPARAM lparam) {
    DWORD owner = 0;
    GetWindowThreadProcessId(hwnd, &owner);
    if (owner == GetCurrentProcessId() && IsWindowVisible(hwnd)) {
        *(BOOL *)lparam = TRUE;
        return FALSE;
    }
    return TRUE;
}

static DWORD WINAPI bootstrap_worker(LPVOID param) {
    (void)param;
    DWORD started = GetTickCount();
    DWORD last_report = 0;
    blog("worker start pid=%lu dir=%s", (unsigned long)GetCurrentProcessId(), g_dir);
    for (;;) {
        HMODULE ga = GetModuleHandleA("GameAssembly.dll");
        BOOL window = FALSE;
        EnumWindows(visible_window_proc, (LPARAM)&window);
        if (ga && window) {
            blog("il2cpp ready ga=%p window=1 elapsed=%lu", (void *)ga,
                 (unsigned long)(GetTickCount() - started));
            break;
        }
        DWORD elapsed = GetTickCount() - started;
        if (elapsed >= 240000) {
            blog("wait timeout for il2cpp elapsed=%lu ga=%p window=%d",
                 (unsigned long)elapsed, (void *)ga, (int)window);
            return 1;
        }
        if (elapsed - last_report >= 1000) {
            last_report = elapsed;
            blog("waiting ga=%p window=%d elapsed=%lu", (void *)ga, (int)window,
                 (unsigned long)elapsed);
        }
        Sleep(100);
    }
    char path[MAX_PATH];
    snprintf(path, MAX_PATH, "%s%csbm.dll", g_dir, (char)92);
    blog("loading sbm.dll path=%s", path);
    HMODULE h = LoadLibraryExA(path, NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
    DWORD err = GetLastError();
    blog("load result h=%p err=%lu", (void *)h, (unsigned long)err);
    return h ? 0 : 2;
}

BOOL APIENTRY DllMain(HMODULE h, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        g_dir[0] = 0;
        g_log[0] = 0;
        GetModuleFileNameA(h, g_dir, MAX_PATH);
        char *slash = strrchr(g_dir, (char)92);
        if (slash) *slash = 0;
        snprintf(g_log, MAX_PATH, "%s%csbm_bootstrap.log", g_dir, (char)92);
        InitializeCriticalSection(&g_cs);
        CreateThread(NULL, 0, bootstrap_worker, NULL, 0, NULL);
    }
    return TRUE;
}