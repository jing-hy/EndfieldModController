// SPDX-License-Identifier: AGPL-3.0-only
//! Tauri 壳入口：单窗口直出主界面（第一时间渲染现有 `BootOverlay.vue` 加载页），
//! 后台线程并行拉起 Python Bridge，就绪后无缝进入主界面。

mod backend;
mod router;
mod splash;

use backend::BackendManager;
use std::path::PathBuf;
use std::sync::Arc;
use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};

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

fn parse_rgb(hex: &str) -> tauri::window::Color {
    let clean = hex.trim_start_matches('#');
    let r = u8::from_str_radix(&clean[0..2], 16).unwrap_or(238);
    let g = u8::from_str_radix(&clean[2..4], 16).unwrap_or(242);
    let b = u8::from_str_radix(&clean[4..6], 16).unwrap_or(247);
    tauri::window::Color(r, g, b, 255)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let data_root = detect_data_root();
    let bg_color = parse_rgb(splash::detect_background_hex(&data_root));
    let manager = BackendManager::new(data_root);

    let app = tauri::Builder::default()
        .manage(Arc::clone(&manager))
        .invoke_handler(tauri::generate_handler![
            router::backend_status,
            router::backend_invoke,
            router::retry_backend,
            router::open_logs_dir,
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
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building EndfieldModController Tauri shell");

    app.run(move |app_handle, event| {
        if let RunEvent::Exit = event {
            if let Some(mgr) = app_handle.try_state::<Arc<BackendManager>>() {
                mgr.shutdown();
            }
        }
    });
}
