// SPDX-License-Identifier: AGPL-3.0-only
//! 主壳单实例互斥锁（修复 H3）：防止双击两次并发打开两个窗口与争抢后端缓存。

#[cfg(target_os = "windows")]
mod imp {
    use std::ffi::OsStr;
    use std::os::windows::ffi::OsStrExt;

    const ERROR_ALREADY_EXISTS: u32 = 183;
    const SW_RESTORE: i32 = 9;
    const MUTEX_NAME: &str = "Local\\EndfieldModController_MainShell";
    const WINDOW_TITLE: &str = "EndfieldModController";

    #[link(name = "kernel32")]
    extern "system" {
        fn CreateMutexW(
            lp_mutex_attributes: *const core::ffi::c_void,
            b_initial_owner: i32,
            lp_name: *const u16,
        ) -> isize;
        fn GetLastError() -> u32;
        fn CloseHandle(h_object: isize) -> i32;
    }

    #[link(name = "user32")]
    extern "system" {
        fn FindWindowW(lp_class_name: *const u16, lp_window_name: *const u16) -> isize;
        fn ShowWindow(hwnd: isize, n_cmd_show: i32) -> i32;
        fn SetForegroundWindow(hwnd: isize) -> i32;
    }

    fn to_wide(s: &str) -> Vec<u16> {
        OsStr::new(s).encode_wide().chain(Some(0)).collect()
    }

    pub struct SingleInstanceGuard {
        handle: isize,
    }

    impl SingleInstanceGuard {
        pub fn acquire() -> Option<Self> {
            unsafe {
                let name = to_wide(MUTEX_NAME);
                let handle = CreateMutexW(core::ptr::null(), 0, name.as_ptr());
                if handle == 0 {
                    // 创建互斥锁失败时不阻断正常启动，只记录。
                    return Some(Self { handle: 0 });
                }
                if GetLastError() == ERROR_ALREADY_EXISTS {
                    let _ = CloseHandle(handle);
                    focus_existing_window();
                    return None;
                }
                Some(Self { handle })
            }
        }
    }

    impl Drop for SingleInstanceGuard {
        fn drop(&mut self) {
            if self.handle != 0 {
                unsafe {
                    let _ = CloseHandle(self.handle);
                }
                self.handle = 0;
            }
        }
    }

    fn focus_existing_window() {
        unsafe {
            let title = to_wide(WINDOW_TITLE);
            let hwnd = FindWindowW(core::ptr::null(), title.as_ptr());
            if hwnd != 0 {
                let _ = ShowWindow(hwnd, SW_RESTORE);
                let _ = SetForegroundWindow(hwnd);
            }
        }
    }
}

#[cfg(not(target_os = "windows"))]
mod imp {
    pub struct SingleInstanceGuard;

    impl SingleInstanceGuard {
        pub fn acquire() -> Option<Self> {
            Some(Self)
        }
    }
}

pub use imp::SingleInstanceGuard;
