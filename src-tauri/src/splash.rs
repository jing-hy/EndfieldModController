// SPDX-License-Identifier: AGPL-3.0-only
//! 启动底色探测：读取用户 `config.json` 的主题，避免主窗口首帧闪烁。

use crate::domain::boot::detect_background_hex_from_theme;
use serde_json::Value;
use std::fs;
use std::path::Path;

pub fn detect_background_hex(data_root: &Path) -> &'static str {
    let cfg_path = data_root.join("config.json");
    let theme = fs::read_to_string(cfg_path)
        .ok()
        .and_then(|s| serde_json::from_str::<Value>(&s).ok())
        .and_then(|v| v.get("theme").and_then(Value::as_str).map(String::from));

    detect_background_hex_from_theme(theme.as_deref())
}
