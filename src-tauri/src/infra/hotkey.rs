// SPDX-License-Identifier: AGPL-3.0-only
//! Windows 全局热键监听（`RegisterHotKey` / `UnregisterHotKey` / `PeekMessageW`）。

#[cfg(target_os = "windows")]
mod win {
    use crate::domain::boot::parse_hotkey_spec;
    use std::time::Duration;

    const WM_HOTKEY: u32 = 0x0312;
    const HOTKEY_ID: i32 = 1;
    const PM_REMOVE: u32 = 0x0001;

    #[repr(C)]
    struct Point {
        x: i32,
        y: i32,
    }

    #[repr(C)]
    struct Msg {
        hwnd: isize,
        message: u32,
        w_param: usize,
        l_param: isize,
        time: u32,
        pt: Point,
    }

    #[link(name = "user32")]
    extern "system" {
        fn RegisterHotKey(hwnd: isize, id: i32, fs_modifiers: u32, vk: u32) -> i32;
        fn UnregisterHotKey(hwnd: isize, id: i32) -> i32;
        fn PeekMessageW(lp_msg: *mut Msg, hwnd: isize, min: u32, max: u32, remove: u32) -> i32;
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn GetLastError() -> u32;
    }

    unsafe fn register_spec(text: &str, on_error: &impl Fn(Option<String>)) -> bool {
        let spec = match parse_hotkey_spec(text) {
            Ok(s) => s,
            Err(err) => {
                eprintln!("[overlay-hotkey] {err}");
                on_error(Some(err));
                return false;
            }
        };
        let ok = RegisterHotKey(0, HOTKEY_ID, spec.modifiers, spec.vk) != 0;
        if ok {
            on_error(None);
        } else {
            let code = GetLastError();
            let err = format!("全局热键「{text}」注册失败（可能被其他程序占用，错误码 {code}）");
            eprintln!("[overlay-hotkey] {err}");
            on_error(Some(err));
        }
        ok
    }

    pub fn spawn<FStop, FGet, FErr, FTrig>(
        is_stopping: FStop,
        current_hotkey: FGet,
        on_error: FErr,
        on_trigger: FTrig,
    ) where
        FStop: Fn() -> bool + Send + 'static,
        FGet: Fn() -> String + Send + 'static,
        FErr: Fn(Option<String>) + Send + 'static,
        FTrig: Fn() + Send + 'static,
    {
        std::thread::Builder::new()
            .name("tauri-overlay-hotkey".into())
            .spawn(move || unsafe {
                let mut active = current_hotkey();
                let mut registered = register_spec(&active, &on_error);
                let mut msg = std::mem::zeroed::<Msg>();
                while !is_stopping() {
                    let desired = current_hotkey();
                    if desired != active {
                        if registered {
                            let _ = UnregisterHotKey(0, HOTKEY_ID);
                        }
                        active = desired;
                        registered = register_spec(&active, &on_error);
                    }
                    while PeekMessageW(&mut msg, 0, 0, 0, PM_REMOVE) != 0 {
                        if msg.message == WM_HOTKEY && msg.w_param == HOTKEY_ID as usize {
                            on_trigger();
                        }
                    }
                    std::thread::sleep(Duration::from_millis(35));
                }
                if registered {
                    let _ = UnregisterHotKey(0, HOTKEY_ID);
                }
            })
            .ok();
    }
}

pub fn spawn<FStop, FGet, FErr, FTrig>(
    is_stopping: FStop,
    current_hotkey: FGet,
    on_error: FErr,
    on_trigger: FTrig,
) where
    FStop: Fn() -> bool + Send + 'static,
    FGet: Fn() -> String + Send + 'static,
    FErr: Fn(Option<String>) + Send + 'static,
    FTrig: Fn() + Send + 'static,
{
    #[cfg(target_os = "windows")]
    win::spawn(is_stopping, current_hotkey, on_error, on_trigger);
    #[cfg(not(target_os = "windows"))]
    {
        let _ = (is_stopping, current_hotkey, on_error, on_trigger);
    }
}
