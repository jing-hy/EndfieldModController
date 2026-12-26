// SPDX-License-Identifier: AGPL-3.0-only
//! Batch 1 底层感知与高频轻工具用例编排（零 OS / 零 infra 依赖）。

use crate::domain::device::{build_report, DeviceInfoReport};
use crate::domain::filewatch;
use crate::domain::hot_reload::{
    controller_key_sequence, multi_instance_verdict, pick_game_window, DEFAULT_WINDOW_KEYWORDS,
    FOREGROUND_SETTLE_MS, GAME_PROCESS_NAMES, GAP_MS_CONTROLLER, HOLD_MS_CONTROLLER, HOLD_MS_F10,
    VK_F10,
};
use crate::domain::paths::loads_tolerant;
use crate::domain::ports::{FilePort, ProcessPort, SystemInfoPort, WindowInputPort};
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

/// `game_running`：返回运行中 Endfield.exe 的 PID 列表（兼容原 Python 字段）。
pub fn game_running(procs: &dyn ProcessPort) -> Value {
    let pids: Vec<u32> = procs.image_pids(GAME_PROCESS_NAMES).into_iter().collect();
    json!({
        "running": !pids.is_empty(),
        "count": pids.len(),
        "pids": pids,
    })
}

/// 读取 `config.json` 的轻量辅助（仅走 `FilePort`）。
fn read_config_json(files: &dyn FilePort, data_root: &Path) -> Value {
    let cfg_path = data_root.join("config.json");
    files
        .read_text_tolerant(&cfg_path)
        .ok()
        .and_then(|s| loads_tolerant(&s).ok())
        .unwrap_or_else(|| json!({}))
}

fn resolve_runtime_path(data_root: &Path, cfg: &Value) -> PathBuf {
    let raw = cfg
        .get("runtime_dir")
        .and_then(Value::as_str)
        .map(str::trim)
        .unwrap_or("");
    if raw.is_empty() {
        return data_root.join("runtime");
    }
    let p = PathBuf::from(raw);
    if p.is_absolute() {
        p
    } else {
        data_root.join(p)
    }
}

/// 解析当前生效的 XXMI Launcher 映像名（若未配置返回 `None`）。
pub fn xxmi_running(files: &dyn FilePort, procs: &dyn ProcessPort, data_root: &Path) -> Value {
    let cfg = read_config_json(files, data_root);
    let raw = cfg
        .get("xxmi_launcher_exe")
        .or_else(|| cfg.get("xxmi_launcher_path"))
        .and_then(Value::as_str)
        .map(str::trim)
        .unwrap_or("");
    let exe_path = if !raw.is_empty() {
        Some(PathBuf::from(raw))
    } else {
        let builtin = resolve_runtime_path(data_root, &cfg)
            .join("XXMI")
            .join("Resources")
            .join("Bin")
            .join("XXMI Launcher.exe");
        if files.is_file(&builtin) {
            Some(builtin)
        } else {
            None
        }
    };
    let Some(path) = exe_path else {
        return json!({
            "running": false,
            "reason": "未配置 XXMI Launcher 路径",
        });
    };
    let Some(name) = path.file_name().and_then(|s| s.to_str()) else {
        return json!({ "running": false, "count": 0 });
    };
    let pids = procs.image_pids(&[name]);
    json!({
        "running": !pids.is_empty(),
        "count": pids.len(),
    })
}

/// `game_multi_instance_status`：防多开检查。
pub fn game_multi_instance_status(
    files: &dyn FilePort,
    procs: &dyn ProcessPort,
    data_root: &Path,
) -> Value {
    let cfg = read_config_json(files, data_root);
    let prevent = cfg
        .get("prevent_game_multi_instance")
        .and_then(Value::as_bool)
        .unwrap_or(true);
    let pids = procs.image_pids(GAME_PROCESS_NAMES);
    let running_names = if pids.is_empty() {
        Vec::new()
    } else {
        GAME_PROCESS_NAMES.iter().map(|s| (*s).to_string()).collect()
    };
    multi_instance_verdict(running_names, prevent)
}

/// `device_info`：采集原始系统信息并计算 CUDA 架构与 DLSS5 硬件前提。
pub fn device_info(sys: &dyn SystemInfoPort, refresh: bool) -> DeviceInfoReport {
    build_report(sys.collect_raw(refresh))
}

/// `file_watchdog_ack`：标记指定（或全部）关键文件告警已读。
pub fn file_watchdog_ack(
    files: &dyn FilePort,
    data_root: &Path,
    keys: Option<&[String]>,
) -> Value {
    let cfg = read_config_json(files, data_root);
    let state_path = resolve_runtime_path(data_root, &cfg)
        .join("_state")
        .join("file_watch.json");
    let mut state = files
        .read_text_tolerant(&state_path)
        .ok()
        .and_then(|s| loads_tolerant(&s).ok())
        .unwrap_or_else(|| json!({ "files": {} }));
    let changed = filewatch::apply_ack(&mut state, keys);
    if changed > 0 {
        if let Ok(text) = serde_json::to_string_pretty(&state) {
            let _ = files.write_text_atomic(&state_path, &(text + "\n"));
        }
    }
    json!({
        "ok": true,
        "acknowledged": changed,
    })
}

fn window_keywords_from_cfg(cfg: &Value) -> Vec<String> {
    let mut out = Vec::new();
    match cfg.get("game_window_keywords") {
        Some(Value::String(s)) => {
            for part in s.replace('，', ",").split(',') {
                let t = part.trim();
                if !t.is_empty() {
                    out.push(t.to_string());
                }
            }
        }
        Some(Value::Array(arr)) => {
            for item in arr {
                if let Some(s) = item.as_str() {
                    let t = s.trim();
                    if !t.is_empty() {
                        out.push(t.to_string());
                    }
                }
            }
        }
        _ => {}
    }
    if out.is_empty() {
        DEFAULT_WINDOW_KEYWORDS.iter().map(|s| (*s).to_string()).collect()
    } else {
        out
    }
}

/// 给游戏主窗口发 F10（3DMigoto `config_reload`）。
pub fn send_hot_reload_f10(
    files: &dyn FilePort,
    input: &dyn WindowInputPort,
    data_root: &Path,
) -> Value {
    let cfg = read_config_json(files, data_root);
    let keywords = window_keywords_from_cfg(&cfg);
    let rows = input.list_game_windows(&keywords, GAME_PROCESS_NAMES);
    let Some(best) = pick_game_window(&rows, &keywords) else {
        return json!({
            "ok": false,
            "message": "没找到可发键的游戏窗口（按进程名 Endfield.exe 找、并会跳过覆盖层）",
            "keywords": keywords,
            "candidates": rows,
        });
    };

    let focused = input.try_foreground(best.hwnd, 3, 120);
    input.sleep_ms(FOREGROUND_SETTLE_MS);
    let mut sent = 0u32;
    for attempt in 1..=2 {
        if let Err(err) = input.send_key(VK_F10, HOLD_MS_F10) {
            return json!({
                "ok": false,
                "message": format!("发送 F10 失败: {err}"),
                "hwnd": best.hwnd,
                "window": best.title,
            });
        }
        sent += 1;
        if attempt == 1 {
            input.sleep_ms(450);
        }
    }
    input.sleep_ms(600);
    json!({
        "ok": true,
        "hwnd": best.hwnd,
        "window": best.title,
        "keywords": keywords,
        "focused": focused || input.is_foreground(best.hwnd),
        "sent": sent,
    })
}

/// 按控制器面板协议发送动作键序列（`F13+n` 逐位 + `F24` 提交）。
#[allow(dead_code)]
pub fn send_controller_keys(
    files: &dyn FilePort,
    input: &dyn WindowInputPort,
    data_root: &Path,
    wire_id: i64,
) -> Value {
    let sequence = controller_key_sequence(wire_id);
    if sequence.is_empty() {
        return json!({
            "ok": false,
            "message": format!("无效的面板动作号: {wire_id}"),
        });
    }
    let cfg = read_config_json(files, data_root);
    let keywords = window_keywords_from_cfg(&cfg);
    let rows = input.list_game_windows(&keywords, GAME_PROCESS_NAMES);
    let Some(best) = pick_game_window(&rows, &keywords) else {
        return json!({
            "ok": false,
            "message": "没找到可发键的游戏窗口",
        });
    };
    let focused = input.try_foreground(best.hwnd, 3, 120);
    input.sleep_ms(FOREGROUND_SETTLE_MS);
    let mut sent = 0u32;
    for vk in &sequence {
        if let Err(err) = input.send_key(*vk, HOLD_MS_CONTROLLER) {
            return json!({
                "ok": false,
                "hwnd": best.hwnd,
                "window": best.title,
                "sent": sent,
                "message": format!("发送控制键失败: {err}"),
            });
        }
        sent += 1;
        input.sleep_ms(GAP_MS_CONTROLLER);
    }
    json!({
        "ok": true,
        "hwnd": best.hwnd,
        "window": best.title,
        "focused": focused,
        "sent": sent,
        "keys": sequence,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::domain::hot_reload::GameWindowRow;
    use std::collections::{BTreeMap, BTreeSet};
    use std::sync::Mutex;

    struct FakeFiles {
        data: Mutex<BTreeMap<PathBuf, String>>,
    }

    impl FilePort for FakeFiles {
        fn is_file(&self, path: &Path) -> bool {
            self.data.lock().unwrap().contains_key(path)
        }
        fn read_text_tolerant(&self, path: &Path) -> Result<String, String> {
            self.data
                .lock()
                .unwrap()
                .get(path)
                .cloned()
                .ok_or_else(|| "not found".into())
        }
        fn write_text_atomic(&self, path: &Path, text: &str) -> Result<(), String> {
            self.data.lock().unwrap().insert(path.to_path_buf(), text.to_string());
            Ok(())
        }
    }

    struct FakeProcs {
        pids: BTreeSet<u32>,
    }

    impl ProcessPort for FakeProcs {
        fn image_pids(&self, _image_names: &[&str]) -> BTreeSet<u32> {
            self.pids.clone()
        }
    }

    struct FakeInput {
        rows: Vec<GameWindowRow>,
        keys: Mutex<Vec<u16>>,
    }

    impl WindowInputPort for FakeInput {
        fn list_game_windows(&self, _keywords: &[String], _process_names: &[&str]) -> Vec<GameWindowRow> {
            self.rows.clone()
        }
        fn try_foreground(&self, _hwnd: isize, _attempts: usize, _gap_ms: u64) -> bool {
            true
        }
        fn is_foreground(&self, _hwnd: isize) -> bool {
            true
        }
        fn send_key(&self, vk: u16, _hold_ms: u64) -> Result<(), String> {
            self.keys.lock().unwrap().push(vk);
            Ok(())
        }
        fn sleep_ms(&self, _ms: u64) {}
        fn file_mtime_secs(&self, _path: &Path) -> f64 {
            0.0
        }
    }

    #[test]
    fn game_running_and_multi_instance_use_process_port() {
        let files = FakeFiles { data: Mutex::new(BTreeMap::new()) };
        let procs = FakeProcs { pids: [101u32, 202u32].into_iter().collect() };
        let r = game_running(&procs);
        assert_eq!(r["running"], true);
        assert_eq!(r["count"], 2);
        assert_eq!(r["pids"], json!([101, 202]));

        let m = game_multi_instance_status(&files, &procs, Path::new(r"D:\EMC"));
        assert_eq!(m["blocked"], true);
    }

    #[test]
    fn file_watchdog_ack_persists_via_file_port() {
        let root = PathBuf::from(r"D:\EMC");
        let st_path = root.join("runtime").join("_state").join("file_watch.json");
        let mut init = BTreeMap::new();
        init.insert(
            st_path.clone(),
            r#"{"files":{"k1":{"missing":3,"alerted_at":0}}}"#.to_string(),
        );
        let files = FakeFiles { data: Mutex::new(init) };
        let r = file_watchdog_ack(&files, &root, Some(&["k1".into()]));
        assert_eq!(r["acknowledged"], 1);
        let saved: Value = serde_json::from_str(&files.read_text_tolerant(&st_path).unwrap()).unwrap();
        assert_eq!(saved["files"]["k1"]["alerted_at"], 3);
    }

    #[test]
    fn send_hot_reload_f10_skips_overlay_and_sends_twice() {
        let files = FakeFiles { data: Mutex::new(BTreeMap::new()) };
        let input = FakeInput {
            rows: vec![
                GameWindowRow { hwnd: 1, title: "EndfieldPoserOverlay".into(), cls: "Overlay".into(), width: 1920, height: 1080, excluded: true },
                GameWindowRow { hwnd: 42, title: "Endfield".into(), cls: "UnityWndClass".into(), width: 1280, height: 720, excluded: false },
            ],
            keys: Mutex::new(Vec::new()),
        };
        let r = send_hot_reload_f10(&files, &input, Path::new(r"D:\EMC"));
        assert_eq!(r["ok"], true);
        assert_eq!(r["hwnd"], 42);
        assert_eq!(r["sent"], 2);
        assert_eq!(*input.keys.lock().unwrap(), vec![VK_F10, VK_F10]);
    }
}
