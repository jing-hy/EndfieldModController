// SPDX-License-Identifier: AGPL-3.0-only
//! 热重载、控制器按键协议与防多开的纯领域决策。

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

pub const VK_F10: u16 = 0x79;
pub const VK_F13: u16 = 0x7C;
pub const VK_F24: u16 = 0x87;

pub const HOLD_MS_F10: u64 = 180;
pub const HOLD_MS_CONTROLLER: u64 = 160;
pub const GAP_MS_CONTROLLER: u64 = 140;
pub const FOREGROUND_SETTLE_MS: u64 = 300;

pub const DEFAULT_WINDOW_KEYWORDS: &[&str] = &["Endfield", "终末地", "Arknights"];
pub const EXCLUDED_TITLE_HINTS: &[&str] = &["overlay", "poser", "reshade", "imgui", "debug", "console"];
pub const PREFERRED_WINDOW_CLASSES: &[&str] = &["UnityWndClass"];
pub const GAME_PROCESS_NAMES: &[&str] = &["Endfield.exe"];

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GameWindowRow {
    pub hwnd: isize,
    pub title: String,
    pub cls: String,
    pub width: i32,
    pub height: i32,
    pub excluded: bool,
}

/// 从候选窗口中挑出游戏主窗口：先剔覆盖层，再优先 Unity 类名、标题命中、最后比面积。
pub fn pick_game_window<'a>(rows: &'a [GameWindowRow], keywords: &[String]) -> Option<&'a GameWindowRow> {
    let lowered: Vec<String> = keywords.iter().map(|s| s.to_ascii_lowercase()).collect();
    rows.iter()
        .filter(|row| !row.excluded)
        .max_by_key(|row| {
            let class_score = if PREFERRED_WINDOW_CLASSES.contains(&row.cls.as_str()) {
                1
            } else {
                0
            };
            let title_low = row.title.to_ascii_lowercase();
            let title_score = if !title_low.is_empty() && lowered.iter().any(|k| title_low.contains(k.as_str())) {
                1
            } else {
                0
            };
            let area = (row.width.max(0) as i64) * (row.height.max(0) as i64);
            (class_score, title_score, area)
        })
}

/// 控制器面板协议键序列：十进制逐位 `F13+n`，最后 `F24` 提交。
pub fn controller_key_sequence(wire_id: i64) -> Vec<u16> {
    if wire_id <= 0 {
        return Vec::new();
    }
    let mut seq: Vec<u16> = wire_id
        .to_string()
        .bytes()
        .filter(|b| b.is_ascii_digit())
        .map(|b| VK_F13 + (b - b'0') as u16)
        .collect();
    seq.push(VK_F24);
    seq
}

/// 防多开判定结论（与原 Python `check_game_multi_instance` 字段 100% 兼容）。
pub fn multi_instance_verdict(running_names: Vec<String>, prevent: bool) -> Value {
    let running = !running_names.is_empty();
    let blocked = running && prevent;
    let message = if running {
        format!(
            "检测到终末地已经在运行（{}），重复启动可能导致画面异常或崩溃日志互相污染。",
            running_names.join(", ")
        )
    } else {
        "当前未检测到运行中的终末地进程。".into()
    };
    json!({
        "running": running,
        "processes": running_names,
        "prevent": prevent,
        "blocked": blocked,
        "message": message,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(hwnd: isize, title: &str, cls: &str, w: i32, h: i32, excluded: bool) -> GameWindowRow {
        GameWindowRow {
            hwnd,
            title: title.into(),
            cls: cls.into(),
            width: w,
            height: h,
            excluded,
        }
    }

    #[test]
    fn pick_window_excludes_overlay_and_prefers_unity_class() {
        let rows = vec![
            row(1, "EndfieldPoserOverlay", "OverlayWnd", 1920, 1080, true),
            row(2, "Helper", "Generic", 800, 600, false),
            row(3, "Endfield", "UnityWndClass", 1280, 720, false),
        ];
        let picked = pick_game_window(&rows, &["Endfield".into()]).unwrap();
        assert_eq!(picked.hwnd, 3);
    }

    #[test]
    fn controller_sequence_matches_digit_protocol() {
        assert_eq!(controller_key_sequence(0), Vec::<u16>::new());
        assert_eq!(controller_key_sequence(-3), Vec::<u16>::new());
        assert_eq!(controller_key_sequence(25), vec![VK_F13 + 2, VK_F13 + 5, VK_F24]);
    }

    #[test]
    fn multi_instance_respects_prevent_flag() {
        let v1 = multi_instance_verdict(vec!["Endfield.exe".into()], true);
        assert_eq!(v1["running"], true);
        assert_eq!(v1["blocked"], true);
        let v2 = multi_instance_verdict(vec!["Endfield.exe".into()], false);
        assert_eq!(v2["running"], true);
        assert_eq!(v2["blocked"], false);
        let v3 = multi_instance_verdict(vec![], true);
        assert_eq!(v3["running"], false);
        assert_eq!(v3["blocked"], false);
    }
}
