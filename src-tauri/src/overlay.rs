// SPDX-License-Identifier: AGPL-3.0-only
//! Tauri 原生覆盖层窗口：无边框、透明、置顶、不进任务栏、不抢焦点。
//!
//! 职责边界：
//! - 窗口创建 / 显隐 / 拖动 / 全局热键（Windows `RegisterHotKey`）全在 Rust 侧完成，
//!   不再依赖 Python 子进程里的 `pywebview` / WinForms 事件循环；
//! - 门禁判断（什么时候允许显示）与动作读写（bootstrap / apply_action / reload …）
//!   仍由 Python 后端提供，这里每 2 秒轮询一次 `overlay_panel_state`。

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
}

impl OverlayState {
    pub fn new() -> Arc<Self> {
        Arc::new(Self {
            visible: AtomicBool::new(false),
            shown_this_session: AtomicBool::new(false),
            stop: AtomicBool::new(false),
            hotkey: Mutex::new(DEFAULT_HOTKEY.to_string()),
        })
    }

    pub fn request_stop(&self) {
        self.stop.store(true, Ordering::SeqCst);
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
}

fn ensure_overlay_window(app: &AppHandle) -> Result<WebviewWindow, String> {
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

pub fn show_overlay(app: &AppHandle, state: &OverlayState) -> Result<(), String> {
    let win = ensure_overlay_window(app)?;
    let _ = win.set_always_on_top(true);
    let _ = win.show();
    state.visible.store(true, Ordering::SeqCst);
    Ok(())
}

pub fn hide_overlay(app: &AppHandle, state: &OverlayState) -> Result<(), String> {
    if let Some(win) = app.get_webview_window(OVERLAY_LABEL) {
        let _ = win.hide();
    }
    state.visible.store(false, Ordering::SeqCst);
    Ok(())
}

pub fn toggle_overlay(app: &AppHandle, state: &OverlayState) -> Result<bool, String> {
    if state.is_visible() {
        hide_overlay(app, state)?;
        Ok(false)
    } else {
        show_overlay(app, state)?;
        Ok(true)
    }
}

/// 后台协调线程：每 2 秒询问后端覆盖层门禁状态，决定自动显示或随游戏退出收起。
pub fn spawn_supervisor(
    app: AppHandle,
    manager: Arc<BackendManager>,
    state: Arc<OverlayState>,
) {
    std::thread::Builder::new()
        .name("tauri-overlay-supervisor".into())
        .spawn(move || {
            while !state.stop.load(Ordering::SeqCst) {
                std::thread::sleep(Duration::from_secs(2));
                if state.stop.load(Ordering::SeqCst) {
                    break;
                }
                if !manager.is_ready() {
                    continue;
                }
                let reply = match manager.invoke("overlay_panel_state", vec![]) {
                    Ok(v) => v,
                    Err(_) => continue,
                };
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
                        let _ = hide_overlay(&app, &state);
                    }
                    continue;
                }
                if should_show && !state.shown_this_session.load(Ordering::SeqCst) {
                    if show_overlay(&app, &state).is_ok() {
                        state.shown_this_session.store(true, Ordering::SeqCst);
                    }
                } else if !game_running && state.shown_this_session.load(Ordering::SeqCst) {
                    state.shown_this_session.store(false, Ordering::SeqCst);
                    let _ = hide_overlay(&app, &state);
                }
            }
        })
        .ok();
}

// ── Windows 全局热键（零额外 crate 依赖）──────────────────────────────────

#[cfg(target_os = "windows")]
mod win_hotkey {
    use super::{toggle_overlay, OverlayState};
    use std::sync::atomic::Ordering;
    use std::sync::Arc;
    use std::time::Duration;
    use tauri::AppHandle;

    const WM_HOTKEY: u32 = 0x0312;
    const MOD_ALT: u32 = 0x0001;
    const MOD_CONTROL: u32 = 0x0002;
    const MOD_SHIFT: u32 = 0x0004;
    const MOD_WIN: u32 = 0x0008;
    const MOD_NOREPEAT: u32 = 0x4000;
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

    fn parse_hotkey(text: &str) -> (u32, u32) {
        let mut mods = MOD_NOREPEAT;
        let mut vk: u32 = 0;
        for part in text.split('+').map(str::trim).filter(|s| !s.is_empty()) {
            let upper = part.to_ascii_uppercase();
            match upper.as_str() {
                "CTRL" | "CONTROL" => mods |= MOD_CONTROL,
                "ALT" => mods |= MOD_ALT,
                "SHIFT" => mods |= MOD_SHIFT,
                "WIN" | "SUPER" | "META" => mods |= MOD_WIN,
                s if s.starts_with('F') => {
                    if let Ok(n) = s[1..].parse::<u32>() {
                        if (1..=24).contains(&n) {
                            vk = 0x6F + n; // VK_F1 = 0x70
                        }
                    }
                }
                s if s.len() == 1 => {
                    let b = s.as_bytes()[0];
                    if b.is_ascii_alphanumeric() {
                        vk = b as u32;
                    }
                }
                _ => {}
            }
        }
        if vk == 0 {
            (MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, 0x78) // Ctrl+Alt+F9
        } else {
            (mods, vk)
        }
    }

    pub fn spawn(app: AppHandle, state: Arc<OverlayState>) {
        std::thread::Builder::new()
            .name("tauri-overlay-hotkey".into())
            .spawn(move || unsafe {
                let mut active = state.current_hotkey();
                let (mut mods, mut vk) = parse_hotkey(&active);
                let mut registered = RegisterHotKey(0, HOTKEY_ID, mods, vk) != 0;
                let mut msg = std::mem::zeroed::<Msg>();
                while !state.stop.load(Ordering::SeqCst) {
                    let desired = state.current_hotkey();
                    if desired != active {
                        if registered {
                            let _ = UnregisterHotKey(0, HOTKEY_ID);
                        }
                        active = desired;
                        let (m, v) = parse_hotkey(&active);
                        mods = m;
                        vk = v;
                        registered = RegisterHotKey(0, HOTKEY_ID, mods, vk) != 0;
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
        "backend": "tauri",
    })
}
