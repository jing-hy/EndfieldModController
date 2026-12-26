// SPDX-License-Identifier: AGPL-3.0-only
//! 统一 IPC 路由层：未来将某个后端模块迁入 Rust 时，只需在这里拦截对应 `method`。

use crate::backend::{BackendManager, StatusSnapshot};
use crate::infra::dialog;
use serde_json::{json, Value};
use std::sync::Arc;
use tauri::State;

#[tauri::command]
pub fn backend_status(manager: State<'_, Arc<BackendManager>>) -> StatusSnapshot {
    manager.status()
}

#[tauri::command]
pub fn pick_native_path(
    directory: bool,
    title: Option<String>,
    file_types: Option<Vec<String>>,
    initial_dir: Option<String>,
) -> Value {
    dialog::pick_path(
        directory,
        title.as_deref().unwrap_or(""),
        file_types.as_deref().unwrap_or(&[]),
        initial_dir.as_deref().unwrap_or(""),
    )
}

#[tauri::command]
pub async fn backend_invoke(
    manager: State<'_, Arc<BackendManager>>,
    method: String,
    args: Option<Vec<Value>>,
) -> Result<Value, String> {
    let mgr = Arc::clone(&*manager);
    let call_args = args.unwrap_or_default();

    // 修复 H2：原依赖 pywebview 窗口的三个文件/目录选择入口统一在 Rust 侧直接弹系统原生框。
    match method.as_str() {
        "choose_path" => {
            return tauri::async_runtime::spawn_blocking(move || {
                let directory = call_args.first().and_then(Value::as_bool).unwrap_or(false);
                let title = call_args.get(1).and_then(Value::as_str).unwrap_or("");
                let initial_dir = call_args.get(2).and_then(Value::as_str).unwrap_or("");
                let file_types = call_args
                    .get(3)
                    .and_then(Value::as_array)
                    .map(|arr| {
                        arr.iter()
                            .filter_map(Value::as_str)
                            .map(String::from)
                            .collect::<Vec<_>>()
                    })
                    .unwrap_or_default();
                Ok(dialog::pick_path(directory, title, &file_types, initial_dir))
            })
            .await
            .map_err(|e| format!("打开系统选择框失败: {e}"))?;
        }
        "choose_mod_backup_dir" => {
            return tauri::async_runtime::spawn_blocking(move || {
                let initial_dir = mgr
                    .invoke("mod_backup_status", vec![])
                    .ok()
                    .and_then(|v| {
                        v.get("backup_dir")
                            .or_else(|| v.get("dir"))
                            .and_then(Value::as_str)
                            .map(String::from)
                    })
                    .unwrap_or_default();
                let picked = dialog::pick_path(true, "选择 Mod 备份目录", &[], &initial_dir);
                if picked.get("ok").and_then(Value::as_bool) != Some(true) {
                    return Ok(picked);
                }
                let path_str = picked
                    .get("path")
                    .and_then(Value::as_str)
                    .unwrap_or("")
                    .to_string();
                mgr.invoke("set_mod_backup_dir", vec![json!(path_str)])
            })
            .await
            .map_err(|e| format!("选择备份目录失败: {e}"))?;
        }
        "set_mod_cover" => {
            if call_args.len() == 1 {
                return tauri::async_runtime::spawn_blocking(move || {
                    let mod_id = call_args.first().cloned().unwrap_or(Value::Null);
                    let filters = vec![
                        "图片 (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif)".to_string(),
                    ];
                    let picked = dialog::pick_path(false, "选一张图片当预览图", &filters, "");
                    if picked.get("ok").and_then(Value::as_bool) != Some(true) {
                        return Ok(picked);
                    }
                    let path_str = picked
                        .get("path")
                        .and_then(Value::as_str)
                        .unwrap_or("")
                        .to_string();
                    mgr.invoke("set_mod_cover", vec![mod_id, json!(path_str)])
                })
                .await
                .map_err(|e| format!("选择预览图失败: {e}"))?;
            }
        }
        _ => {}
    }

    // 预留渐进迁移入口：后续将高频模块迁入 Rust 时在此分支本地执行。
    tauri::async_runtime::spawn_blocking(move || mgr.invoke(&method, call_args))
        .await
        .map_err(|e| format!("调度后台调用失败: {e}"))?
}

#[tauri::command]
pub fn retry_backend(manager: State<'_, Arc<BackendManager>>) {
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
