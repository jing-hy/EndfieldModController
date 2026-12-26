// SPDX-License-Identifier: AGPL-3.0-only
//! 统一 IPC 路由层：Batch 1 高频轻接口已在 Rust 本地切流，其余透传 Python Bridge。

use crate::backend::{BackendManager, StatusSnapshot};
use crate::domain::device::DeviceInfoReport;
use crate::domain::ports::{FilePort, ProcessPort, SystemInfoPort, WindowInputPort};
use crate::infra::dialog;
use crate::infra::winlocks::{self, LockHolder};
use crate::usecases::sensing;
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::sync::Arc;
use tauri::State;

/// 组合根注入的 Batch 1 端口集合（路由层与用例层只面对 trait 对象）。
pub struct SensingServices {
    pub files: Arc<dyn FilePort + Send>,
    pub procs: Arc<dyn ProcessPort + Send>,
    pub sysinfo: Arc<dyn SystemInfoPort + Send>,
    pub input: Arc<dyn WindowInputPort + Send>,
}

#[tauri::command]
pub fn backend_status(manager: State<'_, Arc<BackendManager>>) -> StatusSnapshot {
    manager.status()
}

#[tauri::command]
pub fn device_info_rust(
    services: State<'_, Arc<SensingServices>>,
    refresh: Option<bool>,
) -> DeviceInfoReport {
    sensing::device_info(services.sysinfo.as_ref(), refresh.unwrap_or(false))
}

#[tauri::command]
pub fn lock_holders_rust(paths: Vec<String>) -> BTreeMap<String, Vec<LockHolder>> {
    winlocks::lock_holders(&paths)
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
    services: State<'_, Arc<SensingServices>>,
    method: String,
    args: Option<Vec<Value>>,
) -> Result<Value, String> {
    let mgr = Arc::clone(&*manager);
    let svc = Arc::clone(&*services);
    let call_args = args.unwrap_or_default();

    // Batch 1 高频轻接口：Rust 本地零跨进程执行（返回字段与 Python 契约 100% 一致）
    match method.as_str() {
        "game_running" => {
            return tauri::async_runtime::spawn_blocking(move || {
                Ok(sensing::game_running(svc.procs.as_ref()))
            })
            .await
            .map_err(|e| format!("查询游戏进程失败: {e}"))?;
        }
        "xxmi_running" => {
            return tauri::async_runtime::spawn_blocking(move || {
                Ok(sensing::xxmi_running(
                    svc.files.as_ref(),
                    svc.procs.as_ref(),
                    &mgr.data_root,
                ))
            })
            .await
            .map_err(|e| format!("查询 XXMI 进程失败: {e}"))?;
        }
        "game_multi_instance_status" => {
            return tauri::async_runtime::spawn_blocking(move || {
                Ok(sensing::game_multi_instance_status(
                    svc.files.as_ref(),
                    svc.procs.as_ref(),
                    &mgr.data_root,
                ))
            })
            .await
            .map_err(|e| format!("检查防多开状态失败: {e}"))?;
        }
        "file_watchdog_ack" => {
            return tauri::async_runtime::spawn_blocking(move || {
                let keys = call_args
                    .first()
                    .and_then(Value::as_array)
                    .map(|arr| {
                        arr.iter()
                            .filter_map(Value::as_str)
                            .map(String::from)
                            .collect::<Vec<_>>()
                    });
                Ok(sensing::file_watchdog_ack(
                    svc.files.as_ref(),
                    &mgr.data_root,
                    keys.as_deref(),
                ))
            })
            .await
            .map_err(|e| format!("确认文件守护提醒失败: {e}"))?;
        }
        "hot_reload" => {
            // 按 Batch 1 边界决策：Rust 编排「本地查进程 → 调 Python 重铺 Mod → Rust 本地发 F10」
            return tauri::async_runtime::spawn_blocking(move || {
                let running = sensing::game_running(svc.procs.as_ref())
                    .get("running")
                    .and_then(Value::as_bool)
                    .unwrap_or(false);
                if !running {
                    return Ok(json!({
                        "ok": false,
                        "message": "终末地当前没有在运行，无法执行热重载。",
                    }));
                }
                let prepared = mgr.invoke("prepare", vec![])?;
                if prepared.get("ok").and_then(Value::as_bool) == Some(false) {
                    let message = prepared
                        .get("message")
                        .and_then(Value::as_str)
                        .unwrap_or("重铺 Mod 失败，未确认热重载生效")
                        .to_string();
                    return Ok(json!({
                        "ok": false,
                        "message": message,
                        "prepare": prepared,
                        "f10": {},
                    }));
                }
                let sent = sensing::send_hot_reload_f10(
                    svc.files.as_ref(),
                    svc.input.as_ref(),
                    &mgr.data_root,
                );
                let ok = sent.get("ok").and_then(Value::as_bool).unwrap_or(false);
                let message = if ok {
                    "已重铺 Mod 并发送 F10 热重载信号".to_string()
                } else {
                    sent.get("message")
                        .and_then(Value::as_str)
                        .unwrap_or("发送 F10 失败")
                        .to_string()
                };
                Ok(json!({
                    "ok": ok,
                    "message": message,
                    "prepare": prepared,
                    "f10": sent,
                }))
            })
            .await
            .map_err(|e| format!("执行热重载失败: {e}"))?;
        }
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
