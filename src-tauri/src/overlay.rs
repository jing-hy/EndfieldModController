// SPDX-License-Identifier: AGPL-3.0-only
//! Tauri 原生覆盖层窗口：无边框、透明、置顶、不进任务栏、不抢焦点。
//!
//! 职责边界：
//! - 窗口创建 / 显隐 / 拖动 / 全局热键（Windows `RegisterHotKey`）全在 Rust 侧完成；
//! - 所有窗口操作统一派发至界面主线程（修复 M1，避免 WebView2 跨线程异常）；
//! - 热键解析复用 `domain::boot::parse_hotkey_spec`，失败时记录日志并暴露错误状态（修复 M1）；
//! - 监督线程使用独立短超时客户端并支持关窗立即中断（修复 M2）。

use crate::backend::BackendManager;
use serde_json::{json, Value};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tauri::{AppHandle, Manager, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

pub const OVERLAY_LABEL: &str = "overlay";
const OVERLAY_WIDTH: f64 = 340.0;
const OVERLAY_HEIGHT: f64 = 560.0;
const DEFAULT_HOTKEY: &str = "Ctrl+Alt+F9";

pub struct OverlayState {
    visible: AtomicBool,
    shown_this_session: AtomicBool,
    stop: AtomicBool,
    hotkey: Mutex<String>,
    hotkey_error: Mutex<Option<String>>,
}

impl OverlayState {
    pub fn new() -> Arc<Self> {
        Arc::new(Self {
            visible: AtomicBool::new(false),
            shown_this_session: AtomicBool::new(false),
            stop: AtomicBool::new(false),
            hotkey: Mutex::new(DEFAULT_HOTKEY.to_string()),
            hotkey_error: Mutex::new(None),
        })
    }

    pub fn request_stop(&self) {
        self.stop.store(true, Ordering::SeqCst);
    }

    pub fn is_stopping(&self) -> bool {
        self.stop.load(Ordering::SeqCst)
    }

    pub fn is_visible(&self) -> bool {
        self.visible.load(Ordering::SeqCst)
    }

    pub fn current_hotkey(&self) -> String {
        self.hotkey
            .lock()
            .map(|g| g.clone())
            .unwrap_or_else(|_| DEFAULT_HOTKEY.to_string())
    }

    pub fn set_hotkey_error(&self, err: Option<String>) {
        if let Ok(mut guard) = self.hotkey_error.lock() {
            *guard = err;
        }
    }

    pub fn hotkey_error(&self) -> Option<String> {
        self.hotkey_error.lock().ok().and_then(|g| g.clone())
    }
}

fn ensure_overlay_window_on_main(app: &AppHandle) -> Result<WebviewWindow, String> {
    if let Some(win) = app.get_webview_window(OVERLAY_LABEL) {
        return Ok(win);
    }
    WebviewWindowBuilder::new(
        app,
        OVERLAY_LABEL,
        WebviewUrl::App("overlay/overlay.html".into()),
    )
    .title("统一面板")
    .inner_size(OVERLAY_WIDTH, OVERLAY_HEIGHT)
    .decorations(false)
    .transparent(true)
    .always_on_top(true)
    .skip_taskbar(true)
    .resizable(false)
    .focused(false)
    .visible(false)
    .build()
    .map_err(|e| format!("创建覆盖层窗口失败: {e}"))
}

fn show_overlay_dispatch(app: &AppHandle, state: &Arc<OverlayState>) {
    if state.is_stopping() {
        return;
    }
    let handle = app.clone();
    let st = Arc::clone(state);
    let _ = app.run_on_main_thread(move || {
        if st.is_stopping() {
            return;
        }
        if let Ok(win) = ensure_overlay_window_on_main(&handle) {
            let _ = win.set_always_on_top(true);
            let _ = win.show();
            st.visible.store(true, Ordering::SeqCst);
        }
    });
}

fn hide_overlay_dispatch(app: &AppHandle, state: &Arc<OverlayState>) {
    let handle = app.clone();
    let st = Arc::clone(state);
    let _ = app.run_on_main_thread(move || {
        if let Some(win) = handle.get_webview_window(OVERLAY_LABEL) {
            let _ = win.hide();
        }
        st.visible.store(false, Ordering::SeqCst);
    });
}

pub fn show_overlay(app: &AppHandle, state: &Arc<OverlayState>) -> Result<(), String> {
    show_overlay_dispatch(app, state);
    Ok(())
}

pub fn hide_overlay(app: &AppHandle, state: &Arc<OverlayState>) -> Result<(), String> {
    hide_overlay_dispatch(app, state);
    Ok(())
}

pub fn toggle_overlay(app: &AppHandle, state: &Arc<OverlayState>) -> Result<bool, String> {
    if state.is_visible() {
        hide_overlay_dispatch(app, state);
        Ok(false)
    } else {
        show_overlay_dispatch(app, state);
        Ok(true)
    }
}

/// 可中断等待：关窗时最多 100ms 内退出监督线程。
fn interruptible_sleep(state: &OverlayState, total_ms: u64) -> bool {
    let mut elapsed = 0u64;
    while elapsed < total_ms {
        if state.is_stopping() {
            return false;
        }
        let step = (total_ms - elapsed).min(100);
        std::thread::sleep(Duration::from_millis(step));
        elapsed += step;
    }
    !state.is_stopping()
}

/// 后台协调线程：每 2 秒用独立短超时客户端询问覆盖层门禁状态。
pub fn spawn_supervisor(
    app: AppHandle,
    manager: Arc<BackendManager>,
    state: Arc<OverlayState>,
) {
    std::thread::Builder::new()
        .name("tauri-overlay-supervisor".into())
        .spawn(move || {
            while interruptible_sleep(&state, 2000) {
                if !manager.is_ready() {
                    continue;
                }
                let reply = match manager.invoke_fast("overlay_panel_state", vec![]) {
                    Ok(v) => v,
                    Err(_) => continue,
                };
                if state.is_stopping() {
                    break;
                }
                let enabled = reply.get("enabled").and_then(Value::as_bool).unwrap_or(false);
                let should_show = reply
                    .get("should_show")
                    .and_then(Value::as_bool)
                    .unwrap_or(false);
                let game_running = reply
                    .get("game_running")
                    .and_then(Value::as_bool)
                    .unwrap_or(false);
                if let Some(hk) = reply.get("hotkey").and_then(Value::as_str) {
                    let trimmed = hk.trim();
                    if !trimmed.is_empty() {
                        if let Ok(mut guard) = state.hotkey.lock() {
                            *guard = trimmed.to_string();
                        }
                    }
                }
                if !enabled {
                    state.shown_this_session.store(false, Ordering::SeqCst);
                    if state.is_visible() {
                        hide_overlay_dispatch(&app, &state);
                    }
                    continue;
                }
                if should_show && !state.shown_this_session.load(Ordering::SeqCst) {
                    show_overlay_dispatch(&app, &state);
                    state.shown_this_session.store(true, Ordering::SeqCst);
                } else if !game_running && state.shown_this_session.load(Ordering::SeqCst) {
                    state.shown_this_session.store(false, Ordering::SeqCst);
                    hide_overlay_dispatch(&app, &state);
                }
            }
        })
        .ok();
}

// ── Windows 全局热键（复用领域层严格解析 + 冲突上报）────────────────────

#[cfg(target_os = "windows")]
mod win_hotkey {
    use super::{toggle_overlay, OverlayState};
    use crate::domain::boot::parse_hotkey_spec;
    use std::sync::Arc;
    use std::time::Duration;
    use tauri::AppHandle;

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

    unsafe fn register_spec(state: &OverlayState, text: &str) -> bool {
        let spec = match parse_hotkey_spec(text) {
            Ok(s) => s,
            Err(err) => {
                eprintln!("[overlay-hotkey] {err}");
                state.set_hotkey_error(Some(err));
                return false;
            }
        };
        let ok = RegisterHotKey(0, HOTKEY_ID, spec.modifiers, spec.vk) != 0;
        if ok {
            state.set_hotkey_error(None);
        } else {
            let code = GetLastError();
            let err = format!("全局热键「{text}」注册失败（可能被其他程序占用，错误码 {code}）");
            eprintln!("[overlay-hotkey] {err}");
            state.set_hotkey_error(Some(err));
        }
        ok
    }

    pub fn spawn(app: AppHandle, state: Arc<OverlayState>) {
        std::thread::Builder::new()
            .name("tauri-overlay-hotkey".into())
            .spawn(move || unsafe {
                let mut active = state.current_hotkey();
                let mut registered = register_spec(&state, &active);
                let mut msg = std::mem::zeroed::<Msg>();
                while !state.is_stopping() {
                    let desired = state.current_hotkey();
                    if desired != active {
                        if registered {
                            let _ = UnregisterHotKey(0, HOTKEY_ID);
                        }
                        active = desired;
                        registered = register_spec(&state, &active);
                    }
                    while PeekMessageW(&mut msg, 0, 0, 0, PM_REMOVE) != 0 {
                        if msg.message == WM_HOTKEY && msg.w_param == HOTKEY_ID as usize {
                            let _ = toggle_overlay(&app, &state);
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

pub fn spawn_hotkey(app: AppHandle, state: Arc<OverlayState>) {
    #[cfg(target_os = "windows")]
    win_hotkey::spawn(app, state);
    #[cfg(not(target_os = "windows"))]
    {
        let _ = (app, state);
    }
}

// ── Tauri Commands ────────────────────────────────────────────────────────

#[tauri::command]
pub fn overlay_show(
    app: AppHandle,
    state: tauri::State<'_, Arc<OverlayState>>,
) -> Result<(), String> {
    show_overlay(&app, &state)
}

#[tauri::command]
pub fn overlay_hide(
    app: AppHandle,
    state: tauri::State<'_, Arc<OverlayState>>,
) -> Result<(), String> {
    hide_overlay(&app, &state)
}

#[tauri::command]
pub fn overlay_toggle(
    app: AppHandle,
    state: tauri::State<'_, Arc<OverlayState>>,
) -> Result<bool, String> {
    toggle_overlay(&app, &state)
}

#[tauri::command]
pub fn overlay_drag(app: AppHandle) -> Result<(), String> {
    if let Some(win) = app.get_webview_window(OVERLAY_LABEL) {
        win.start_dragging()
            .map_err(|e| format!("拖动覆盖层失败: {e}"))?;
    }
    Ok(())
}

#[tauri::command]
pub fn overlay_status(state: tauri::State<'_, Arc<OverlayState>>) -> Value {
    json!({
        "visible": state.is_visible(),
        "hotkey": state.current_hotkey(),
        "hotkey_error": state.hotkey_error(),
        "backend": "tauri",
    })
}
