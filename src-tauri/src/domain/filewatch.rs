// SPDX-License-Identifier: AGPL-3.0-only
//! 文件守护的纯领域规则：停用后缀识别、孤立缺失与节流判据、确认已读与双字段载荷。

use serde_json::{json, Value};

#[allow(dead_code)] // Batch 5 迁入文件守护完整采样时使用
pub const DISABLED_SUFFIXES: &[&str] = &[
    ".disabled-by-mc",
    ".mc_disabled",
    ".endfieldmodcontroller.disabled",
    ".disabled",
];

/// 判断一个文件条目当前是否满足提醒条件。
pub fn is_alertable(entry: &Value, isolated: bool) -> bool {
    let present = entry.get("present").and_then(Value::as_i64).unwrap_or(0);
    let missing = entry.get("missing").and_then(Value::as_i64).unwrap_or(0);
    let streak = entry.get("streak").and_then(Value::as_i64).unwrap_or(0);
    let alerted = entry.get("alerted_at").and_then(Value::as_i64).unwrap_or(0);

    if present < 1 || streak < 2 {
        return false;
    }
    if !isolated && streak < 5 {
        return false;
    }
    (missing - alerted) >= 2
}

/// 将指定（或全部）键的 `alerted_at` 追平至当前 `missing`，返回更新条目数。
pub fn apply_ack(state: &mut Value, keys: Option<&[String]>) -> usize {
    if !state.is_object() {
        *state = json!({ "files": {} });
    }
    let Some(files) = state.get_mut("files").and_then(Value::as_object_mut) else {
        return 0;
    };
    let targets: Vec<String> = keys
        .map(|arr| {
            arr.iter()
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .collect()
        })
        .unwrap_or_default();

    let mut changed = 0usize;
    for (key, entry) in files.iter_mut() {
        let Some(obj) = entry.as_object_mut() else {
            continue;
        };
        if !targets.is_empty() && !targets.iter().any(|t| t == key) {
            continue;
        }
        let missing = obj.get("missing").and_then(Value::as_i64).unwrap_or(0);
        obj.insert("alerted_at".into(), json!(missing));
        changed += 1;
    }
    changed
}

/// 生成兼容前端两套字段口径（`items/dirs` + `files/flagged/watch_dir/acknowledged`）的提醒载荷。
pub fn build_payload(data_root: &str, items: Vec<Value>, mut dirs: Vec<String>) -> Value {
    if !dirs.iter().any(|d| d == data_root) {
        dirs.push(data_root.to_string());
    }
    let files: Vec<Value> = items
        .iter()
        .map(|item| {
            let mut m = item.clone();
            if let Some(obj) = m.as_object_mut() {
                let name = obj
                    .get("label")
                    .or_else(|| obj.get("key"))
                    .and_then(Value::as_str)
                    .unwrap_or("")
                    .to_string();
                obj.insert("name".into(), json!(name));
            }
            m
        })
        .collect();
    let flagged = !items.is_empty();
    let watch_dir = dirs.first().cloned().unwrap_or_else(|| data_root.to_string());
    json!({
        "items": items,
        "files": files,
        "dirs": dirs,
        "flagged": flagged,
        "watch_dir": watch_dir,
        "acknowledged": !flagged,
        "note": "检测到关键文件在多次启动后反复缺失，可能被安全软件拦截或隔离；建议将相关目录加入白名单后重试。",
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn alertable_enforces_present_streak_isolated_and_throttle() {
        assert!(!is_alertable(&json!({"present": 0, "missing": 5, "streak": 5, "alerted_at": 0}), true));
        assert!(!is_alertable(&json!({"present": 1, "missing": 1, "streak": 1, "alerted_at": 0}), true));
        assert!(is_alertable(&json!({"present": 2, "missing": 2, "streak": 2, "alerted_at": 0}), true));
        assert!(!is_alertable(&json!({"present": 2, "missing": 2, "streak": 2, "alerted_at": 0}), false));
        assert!(is_alertable(&json!({"present": 2, "missing": 5, "streak": 5, "alerted_at": 0}), false));
        assert!(!is_alertable(&json!({"present": 2, "missing": 3, "streak": 3, "alerted_at": 2}), true));
        assert!(is_alertable(&json!({"present": 2, "missing": 4, "streak": 4, "alerted_at": 2}), true));
    }

    #[test]
    fn ack_updates_only_matching_keys() {
        let mut st = json!({
            "files": {
                "a": {"missing": 3, "alerted_at": 0},
                "b": {"missing": 5, "alerted_at": 1}
            }
        });
        assert_eq!(apply_ack(&mut st, Some(&["a".into()])), 1);
        assert_eq!(st["files"]["a"]["alerted_at"], 3);
        assert_eq!(st["files"]["b"]["alerted_at"], 1);
        assert_eq!(apply_ack(&mut st, None), 2);
        assert_eq!(st["files"]["b"]["alerted_at"], 5);
    }

    #[test]
    fn payload_includes_dual_field_sets() {
        let p = build_payload(
            r"D:\EMC",
            vec![json!({"key": "dlss5/nvngx_dlssnr.dll", "label": "DLSS5 NR"})],
            vec![r"D:\EMC\runtime\dlss5".into()],
        );
        assert_eq!(p["flagged"], true);
        assert_eq!(p["acknowledged"], false);
        assert_eq!(p["files"][0]["name"], "DLSS5 NR");
        assert_eq!(p["watch_dir"], r"D:\EMC\runtime\dlss5");
        assert!(p["dirs"].as_array().unwrap().len() == 2);
    }
}
