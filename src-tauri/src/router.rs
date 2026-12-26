// SPDX-License-Identifier: AGPL-3.0-only
//! 统一 IPC 路由层：未来将某个后端模块迁入 Rust 时，只需在这里拦截对应 `method`。

use crate::backend::{BackendManager, StatusSnapshot};
use serde_json::Value;
use std::sync::Arc;
use tauri::State;

#[tauri::command]
pub fn backend_status(manager: State<'_, Arc<BackendManager>>) -> StatusSnapshot {
    manager.status()
}

#[tauri::command]
pub async fn backend_invoke(
    manager: State<'_, Arc<BackendManager>>,
    method: String,
    args: Option<Vec<Value>>,
) -> Result<Value, String> {
    let mgr = Arc::clone(&*manager);
    let call_args = args.unwrap_or_default();

    // 预留渐进迁移入口：后续将高频模块迁入 Rust 时在此分支本地执行。
    tauri::async_runtime::spawn_blocking(move || mgr.invoke(&method, call_args))
        .await
        .map_err(|e| format!("调度后台调用失败: {e}"))?
}

#[tauri::command]
pub fn retry_backend(manager: State<'_, Arc<BackendManager>>) {
    if manager.is_ready() {
        return;
    }
    manager.spawn_start();
}

#[tauri::command]
pub fn open_logs_dir(manager: State<'_, Arc<BackendManager>>) -> Result<(), String> {
    let logs_dir = manager.data_root.join("runtime").join("logs");
    let _ = std::fs::create_dir_all(&logs_dir);
    #[cfg(target_os = "windows")]
    {
        std::process::Command::new("explorer")
            .arg(&logs_dir)
            .spawn()
            .map_err(|e| format!("打开日志目录失败: {e}"))?;
    }
    Ok(())
}
