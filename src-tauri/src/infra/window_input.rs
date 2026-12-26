// SPDX-License-Identifier: AGPL-3.0-only
//! 游戏主窗口枚举、强拉前台与 `SendInput` 真实按键发送（含按下保持时长）。

use crate::domain::hot_reload::GameWindowRow;
use crate::domain::ports::WindowInputPort;
use std::path::Path;
use std::time::Duration;

#[cfg(target_os = "windows")]
mod win {
    use crate::domain::hot_reload::{GameWindowRow, EXCLUDED_TITLE_HINTS};
    use std::path::Path;
    use std::time::Duration;

    const SW_RESTORE: i32 = 9;
    const INPUT_KEYBOARD: u32 = 1;
    const KEYEVENTF_KEYUP: u32 = 0x0002;
    const KEYEVENTF_SCANCODE: u32 = 0x0008;
    const MAPVK_VK_TO_VSC: u32 = 0;
    const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;

    #[repr(C)]
    struct Rect {
        left: i32,
        top: i32,
        right: i32,
        bottom: i32,
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct KeybdInput {
        w_vk: u16,
        w_scan: u16,
        dw_flags: u32,
        time: u32,
        dw_extra_info: usize,
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct MouseInput {
        dx: i32,
        dy: i32,
        mouse_data: u32,
        dw_flags: u32,
        time: u32,
        dw_extra_info: usize,
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct HardwareInput {
        u_msg: u32,
        w_param_l: u16,
        w_param_h: u16,
    }

    #[repr(C)]
    union InputUnion {
        ki: KeybdInput,
        mi: MouseInput,
        hi: HardwareInput,
    }

    #[repr(C)]
    struct Input {
        input_type: u32,
        u: InputUnion,
    }

    type WndEnumProc = unsafe extern "system" fn(hwnd: isize, lparam: isize) -> i32;

    #[link(name = "user32")]
    extern "system" {
        fn EnumWindows(lp_enum_func: WndEnumProc, l_param: isize) -> i32;
        fn IsWindowVisible(hwnd: isize) -> i32;
        fn GetWindowThreadProcessId(hwnd: isize, lpdw_process_id: *mut u32) -> u32;
        fn GetClassNameW(hwnd: isize, lp_class_name: *mut u16, n_max_count: i32) -> i32;
        fn GetWindowTextLengthW(hwnd: isize) -> i32;
        fn GetWindowTextW(hwnd: isize, lp_string: *mut u16, n_max_count: i32) -> i32;
        fn GetWindowRect(hwnd: isize, lp_rect: *mut Rect) -> i32;
        fn GetForegroundWindow() -> isize;
        fn AttachThreadInput(id_attach: u32, id_attach_to: u32, f_attach: i32) -> i32;
        fn IsIconic(hwnd: isize) -> i32;
        fn ShowWindow(hwnd: isize, n_cmd_show: i32) -> i32;
        fn BringWindowToTop(hwnd: isize) -> i32;
        fn SetForegroundWindow(hwnd: isize) -> i32;
        fn MapVirtualKeyW(u_code: u32, u_map_type: u32) -> u32;
        fn SendInput(c_inputs: u32, p_inputs: *const Input, cb_size: i32) -> u32;
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn GetCurrentThreadId() -> u32;
        fn OpenProcess(dw_desired_access: u32, b_inherit_handle: i32, dw_process_id: u32) -> isize;
        fn QueryFullProcessImageNameW(
            h_process: isize,
            dw_flags: u32,
            lp_exe_name: *mut u16,
            lpdw_size: *mut u32,
        ) -> i32;
        fn CloseHandle(h_object: isize) -> i32;
    }

    struct EnumContext<'a> {
        wanted_procs: Vec<String>,
        self_pid: u32,
        rows: &'a mut Vec<GameWindowRow>,
    }

    unsafe fn process_basename(pid: u32) -> String {
        if pid == 0 {
            return String::new();
        }
        let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
        if handle == 0 {
            return String::new();
        }
        let mut size: u32 = 1024;
        let mut buf = vec![0u16; size as usize];
        let ok = QueryFullProcessImageNameW(handle, 0, buf.as_mut_ptr(), &mut size);
        let _ = CloseHandle(handle);
        if ok == 0 {
            return String::new();
        }
        let full = String::from_utf16_lossy(&buf[..size as usize]);
        Path::new(&full)
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_default()
    }

    unsafe fn window_info(hwnd: isize) -> (String, String, i32, i32) {
        let mut cls_buf = [0u16; 256];
        let cls_len = GetClassNameW(hwnd, cls_buf.as_mut_ptr(), cls_buf.len() as i32);
        let cls = if cls_len > 0 {
            String::from_utf16_lossy(&cls_buf[..cls_len as usize])
        } else {
            String::new()
        };

        let text_len = GetWindowTextLengthW(hwnd);
        let title = if text_len > 0 {
            let mut tbuf = vec![0u16; text_len as usize + 1];
            let got = GetWindowTextW(hwnd, tbuf.as_mut_ptr(), tbuf.len() as i32);
            if got > 0 {
                String::from_utf16_lossy(&tbuf[..got as usize])
            } else {
                String::new()
            }
        } else {
            String::new()
        };

        let mut rect = Rect {
            left: 0,
            top: 0,
            right: 0,
            bottom: 0,
        };
        let (width, height) = if GetWindowRect(hwnd, &mut rect) != 0 {
            ((rect.right - rect.left).max(0), (rect.bottom - rect.top).max(0))
        } else {
            (0, 0)
        };
        (cls, title, width, height)
    }

    unsafe extern "system" fn enum_callback(hwnd: isize, lparam: isize) -> i32 {
        let ctx = &mut *(lparam as *mut EnumContext<'_>);
        if IsWindowVisible(hwnd) == 0 {
            return 1;
        }
        let mut pid: u32 = 0;
        let _ = GetWindowThreadProcessId(hwnd, &mut pid);
        if pid == ctx.self_pid || pid == 0 {
            return 1;
        }
        let basename = process_basename(pid).to_ascii_lowercase();
        if basename.is_empty() || !ctx.wanted_procs.iter().any(|w| w == &basename) {
            return 1;
        }
        let (cls, title, width, height) = window_info(hwnd);
        let low = title.to_ascii_lowercase();
        let excluded = EXCLUDED_TITLE_HINTS.iter().any(|h| low.contains(h));
        ctx.rows.push(GameWindowRow {
            hwnd,
            title,
            cls,
            width,
            height,
            excluded,
        });
        1
    }

    pub fn list_game_windows(process_names: &[&str]) -> Vec<GameWindowRow> {
        let mut rows = Vec::new();
        let wanted_procs: Vec<String> = process_names
            .iter()
            .map(|s| s.to_ascii_lowercase())
            .filter(|s| !s.is_empty())
            .collect();
        if wanted_procs.is_empty() {
            return rows;
        }
        let mut ctx = EnumContext {
            wanted_procs,
            self_pid: std::process::id(),
            rows: &mut rows,
        };
        unsafe {
            let _ = EnumWindows(enum_callback, (&mut ctx as *mut EnumContext<'_>) as isize);
        }
        rows
    }

    pub fn force_foreground(hwnd: isize) -> bool {
        unsafe {
            let fg = GetForegroundWindow();
            let cur_tid = GetCurrentThreadId();
            let mut targets: Vec<u32> = Vec::new();
            for win in [fg, hwnd] {
                if win == 0 {
                    continue;
                }
                let tid = GetWindowThreadProcessId(win, std::ptr::null_mut());
                if tid != 0 && tid != cur_tid && !targets.contains(&tid) {
                    targets.push(tid);
                }
            }
            let mut attached = Vec::new();
            for tid in targets {
                if AttachThreadInput(tid, cur_tid, 1) != 0 {
                    attached.push(tid);
                }
            }
            if IsIconic(hwnd) != 0 {
                let _ = ShowWindow(hwnd, SW_RESTORE);
            }
            let _ = BringWindowToTop(hwnd);
            let _ = SetForegroundWindow(hwnd);
            for tid in attached {
                let _ = AttachThreadInput(tid, cur_tid, 0);
            }
            GetForegroundWindow() == hwnd
        }
    }

    pub fn is_foreground(hwnd: isize) -> bool {
        unsafe { GetForegroundWindow() == hwnd }
    }

    pub fn send_key(vk: u16, hold_ms: u64) -> Result<(), String> {
        unsafe {
            let scan = MapVirtualKeyW(vk as u32, MAPVK_VK_TO_VSC) as u16;
            // F13 以上没有硬件扫描码，带 KEYEVENTF_SCANCODE 会变空事件，有扫描码才带
            let scan_flag = if scan != 0 { KEYEVENTF_SCANCODE } else { 0 };
            let emit = |flags: u32| -> Result<(), String> {
                let item = Input {
                    input_type: INPUT_KEYBOARD,
                    u: InputUnion {
                        ki: KeybdInput {
                            w_vk: vk,
                            w_scan: scan,
                            dw_flags: flags | scan_flag,
                            time: 0,
                            dw_extra_info: 0,
                        },
                    },
                };
                let sent = SendInput(1, &item, std::mem::size_of::<Input>() as i32);
                if sent == 0 {
                    Err(format!("SendInput 发送按键 0x{vk:X} 失败"))
                } else {
                    Ok(())
                }
            };
            emit(0)?;
            std::thread::sleep(Duration::from_millis(hold_ms));
            emit(KEYEVENTF_KEYUP)?;
            Ok(())
        }
    }
}

pub struct WinWindowInputAdapter;

impl WindowInputPort for WinWindowInputAdapter {
    fn list_game_windows(&self, _keywords: &[String], process_names: &[&str]) -> Vec<GameWindowRow> {
        #[cfg(target_os = "windows")]
        {
            win::list_game_windows(process_names)
        }
        #[cfg(not(target_os = "windows"))]
        {
            let _ = process_names;
            Vec::new()
        }
    }

    fn try_foreground(&self, hwnd: isize, attempts: usize, gap_ms: u64) -> bool {
        #[cfg(target_os = "windows")]
        {
            let tries = attempts.max(1);
            for i in 0..tries {
                if win::force_foreground(hwnd) {
                    return true;
                }
                if i + 1 < tries {
                    std::thread::sleep(Duration::from_millis(gap_ms));
                }
            }
            win::is_foreground(hwnd)
        }
        #[cfg(not(target_os = "windows"))]
        {
            let _ = (hwnd, attempts, gap_ms);
            false
        }
    }

    fn is_foreground(&self, hwnd: isize) -> bool {
        #[cfg(target_os = "windows")]
        {
            win::is_foreground(hwnd)
        }
        #[cfg(not(target_os = "windows"))]
        {
            let _ = hwnd;
            false
        }
    }

    fn send_key(&self, vk: u16, hold_ms: u64) -> Result<(), String> {
        #[cfg(target_os = "windows")]
        {
            win::send_key(vk, hold_ms)
        }
        #[cfg(not(target_os = "windows"))]
        {
            let _ = (vk, hold_ms);
            Err("发键仅支持 Windows".into())
        }
    }

    fn sleep_ms(&self, ms: u64) {
        std::thread::sleep(Duration::from_millis(ms));
    }

    fn file_mtime_secs(&self, path: &Path) -> f64 {
        std::fs::metadata(path)
            .and_then(|m| m.modified())
            .ok()
            .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
            .map(|d| d.as_secs_f64())
            .unwrap_or(0.0)
    }
}
