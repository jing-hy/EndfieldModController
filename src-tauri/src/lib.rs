// SPDX-License-Identifier: AGPL-3.0-only
//! Tauri 壳入口（组合根）：单实例锁 → 单窗口直出主界面 → 后台并行拉起 Python Bridge。

mod backend;
mod domain;
mod infra;
mod overlay;
mod router;
mod splash;
mod usecases;

use backend::BackendManager;
use domain::boot::parse_rgb_safe;
use infra::device_win::WinDeviceAdapter;
use infra::fs_primitives::FsAdapter;
use infra::process::WinProcessAdapter;
use infra::single_instance::SingleInstanceGuard;
use infra::window_input::WinWindowInputAdapter;
use overlay::OverlayState;
use router::SensingServices;
use std::path::PathBuf;
use std::sync::Arc;
use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder, WindowEvent};

fn detect_data_root() -> PathBuf {
    if cfg!(debug_assertions) {
        if let Ok(cwd) = std::env::current_dir() {
            if cwd.join("endfieldmodcontroller").is_dir() {
                return cwd;
            }
            if let Some(parent) = cwd.parent() {
                if parent.join("endfieldmodcontroller").is_dir() {
                    return parent.to_path_buf();
                }
            }
        }
    }
    std::env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(PathBuf::from))
        .unwrap_or_else(|| PathBuf::from("."))
}

fn rgb_to_tauri_color(hex: &str) -> tauri::window::Color {
    let (r, g, b) = parse_rgb_safe(hex);
    tauri::window::Color(r, g, b, 255)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    // 修复 H3：主壳启动最早期抢占单实例互斥锁；若已有实例运行，唤醒其窗口后立即退出。
    let Some(_instance_guard) = SingleInstanceGuard::acquire() else {
        return;
    };

    let data_root = detect_data_root();
    let bg_color = rgb_to_tauri_color(splash::detect_background_hex(&data_root));
    let manager = BackendManager::new(data_root);
    let overlay_state = OverlayState::new();
    let sensing_services = Arc::new(SensingServices {
        files: Arc::new(FsAdapter),
        procs: Arc::new(WinProcessAdapter),
        sysinfo: Arc::new(WinDeviceAdapter),
        input: Arc::new(WinWindowInputAdapter),
    });

    let app = tauri::Builder::default()
        .manage(Arc::clone(&manager))
        .manage(Arc::clone(&overlay_state))
        .manage(Arc::clone(&sensing_services))
        .on_window_event(|window, event| {
            // 隐藏的 overlay 窗口存活时，关掉 main 主窗口不会自动触发 Tauri 退出，
            // 导致进程与 emc-backend.exe 永远残留在后台。
            if window.label() == "main"
                && matches!(event, WindowEvent::CloseRequested { .. } | WindowEvent::Destroyed)
            {
                let app_handle = window.app_handle();
                if let Some(ov) = app_handle.try_state::<Arc<OverlayState>>() {
                    ov.request_stop();
                }
                if let Some(ov_win) = app_handle.get_webview_window(overlay::OVERLAY_LABEL) {
                    let _ = ov_win.destroy();
                }
                if let Some(mgr) = app_handle.try_state::<Arc<BackendManager>>() {
                    mgr.shutdown();
                }
                app_handle.exit(0);
            }
        })
        .invoke_handler(tauri::generate_handler![
            router::backend_status,
            router::backend_invoke,
            router::retry_backend,
            router::open_logs_dir,
            router::pick_native_path,
            router::device_info_rust,
            router::lock_holders_rust,
            overlay::overlay_show,
            overlay::overlay_hide,
            overlay::overlay_toggle,
            overlay::overlay_drag,
            overlay::overlay_status,
        ])
        .setup(move |app| {
            // 直接创建并显示主窗口，立刻呈现原设计的 BootOverlay.vue 加载页
            let _main = WebviewWindowBuilder::new(
                app,
                "main",
                WebviewUrl::App("index.html".into()),
            )
            .title("EndfieldModController")
            .inner_size(1180.0, 800.0)
            .min_inner_size(980.0, 680.0)
            .background_color(bg_color)
            .visible(true)
            .build()?;

            // 后台线程并行拉起 Python Bridge（零阻塞出窗）
            manager.spawn_start();
            // 原生 Tauri 覆盖层：门禁协调 + Windows 全局热键（不依赖 pywebview）
            overlay::spawn_supervisor(
                app.handle().clone(),
                Arc::clone(&manager),
                Arc::clone(&overlay_state),
            );
            overlay::spawn_hotkey(app.handle().clone(), Arc::clone(&overlay_state));
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building EndfieldModController Tauri shell");

    app.run(move |app_handle, event| {
        if let RunEvent::Exit = event {
            if let Some(ov) = app_handle.try_state::<Arc<OverlayState>>() {
                ov.request_stop();
            }
            if let Some(mgr) = app_handle.try_state::<Arc<BackendManager>>() {
                mgr.shutdown();
            }
        }
    });
}
