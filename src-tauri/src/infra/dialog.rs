// SPDX-License-Identifier: AGPL-3.0-only
//! 系统原生文件/目录选择框（修复 H2）：不依赖 pywebview 窗口。

use serde_json::{json, Value};
use std::path::Path;

/// 解析 pywebview 风格的过滤器字符串（例如 `"图片 (*.png;*.jpg)"`）。
fn parse_filter(raw: &str) -> Option<(String, Vec<String>)> {
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return None;
    }
    if let (Some(l), Some(r)) = (trimmed.find('('), trimmed.rfind(')')) {
        if r > l {
            let label = trimmed[..l].trim().to_string();
            let exts: Vec<String> = trimmed[l + 1..r]
                .split([';', ',', ' '])
                .map(|s| s.trim().trim_start_matches('*').trim_start_matches('.').to_ascii_lowercase())
                .filter(|s| !s.is_empty() && s != "*")
                .collect();
            if !exts.is_empty() {
                return Some((if label.is_empty() { "文件".into() } else { label }, exts));
            }
        }
    }
    None
}

/// 弹出系统原生文件/目录对话框，返回口径与后端 `_native_file_dialog` 一致。
pub fn pick_path(
    directory: bool,
    title: &str,
    file_types: &[String],
    initial_dir: &str,
) -> Value {
    let mut dialog = rfd::FileDialog::new();
    if !title.trim().is_empty() {
        dialog = dialog.set_title(title);
    }
    if !initial_dir.trim().is_empty() {
        let p = Path::new(initial_dir);
        if p.is_dir() {
            dialog = dialog.set_directory(p);
        } else if let Some(parent) = p.parent() {
            if parent.is_dir() {
                dialog = dialog.set_directory(parent);
            }
        }
    }
    if !directory {
        for ft in file_types {
            if let Some((label, exts)) = parse_filter(ft) {
                let ext_refs: Vec<&str> = exts.iter().map(String::as_str).collect();
                dialog = dialog.add_filter(label, &ext_refs);
            }
        }
    }

    let picked = if directory {
        dialog.pick_folder()
    } else {
        dialog.pick_file()
    };

    match picked {
        Some(path) => json!({
            "ok": true,
            "path": path.to_string_lossy().to_string(),
        }),
        None => json!({
            "ok": false,
            "cancelled": true,
            "message": "已取消选择",
        }),
    }
}
