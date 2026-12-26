// SPDX-License-Identifier: AGPL-3.0-only
//! 启动与覆盖层的纯领域判断：主题、安全颜色解析、热键解析与后端启动代次状态机。

pub const DEFAULT_LIGHT_HEX: &str = "#eef2f7";
pub const DEFAULT_DARK_HEX: &str = "#0a0e13";

pub const MOD_ALT: u32 = 0x0001;
pub const MOD_CONTROL: u32 = 0x0002;
pub const MOD_SHIFT: u32 = 0x0004;
pub const MOD_WIN: u32 = 0x0008;
pub const MOD_NOREPEAT: u32 = 0x4000;

/// 明确只有 "dark" 才视作深色；缺省、空串或异常值一律回退浅色（避免 L1 误判）。
pub fn is_dark_theme(value: Option<&str>) -> bool {
    matches!(value.map(|s| s.trim().to_ascii_lowercase()).as_deref(), Some("dark"))
}

pub fn detect_background_hex_from_theme(value: Option<&str>) -> &'static str {
    if is_dark_theme(value) {
        DEFAULT_DARK_HEX
    } else {
        DEFAULT_LIGHT_HEX
    }
}

/// 安全解析 `#RRGGBB` / `RRGGBB` 十六进制颜色，绝不越界或 panic（修复 L1）。
pub fn parse_rgb_safe(hex: &str) -> (u8, u8, u8) {
    let clean = hex.trim().trim_start_matches('#');
    if clean.len() == 6 && clean.is_ascii() {
        if let (Ok(r), Ok(g), Ok(b)) = (
            u8::from_str_radix(&clean[0..2], 16),
            u8::from_str_radix(&clean[2..4], 16),
            u8::from_str_radix(&clean[4..6], 16),
        ) {
            return (r, g, b);
        }
    }
    (238, 242, 247) // #eef2f7
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HotkeySpec {
    pub modifiers: u32,
    pub vk: u32,
}

/// 严格解析全局热键组合，支持 F1~F24、字母数字及常见特殊键（修复 M1）。
pub fn parse_hotkey_spec(text: &str) -> Result<HotkeySpec, String> {
    let trimmed = text.trim();
    if trimmed.is_empty() {
        return Err("热键不能为空".into());
    }
    let mut mods = MOD_NOREPEAT;
    let mut vk: Option<u32> = None;

    for raw in trimmed.split('+').map(str::trim).filter(|s| !s.is_empty()) {
        let upper = raw.to_ascii_uppercase();
        match upper.as_str() {
            "CTRL" | "CONTROL" => mods |= MOD_CONTROL,
            "ALT" => mods |= MOD_ALT,
            "SHIFT" => mods |= MOD_SHIFT,
            "WIN" | "SUPER" | "META" => mods |= MOD_WIN,
            "SPACE" => vk = Some(0x20),
            "TAB" => vk = Some(0x09),
            "INSERT" | "INS" => vk = Some(0x2D),
            "DELETE" | "DEL" => vk = Some(0x2E),
            "HOME" => vk = Some(0x24),
            "END" => vk = Some(0x23),
            "PAGEUP" | "PGUP" => vk = Some(0x21),
            "PAGEDOWN" | "PGDN" => vk = Some(0x22),
            "ESC" | "ESCAPE" => vk = Some(0x1B),
            s if s.starts_with('F') => {
                let n = s[1..]
                    .parse::<u32>()
                    .map_err(|_| format!("不支持的功能键: {raw}"))?;
                if (1..=24).contains(&n) {
                    vk = Some(0x6F + n); // VK_F1 = 0x70
                } else {
                    return Err(format!("功能键超出范围 (F1-F24): {raw}"));
                }
            }
            s if s.len() == 1 && s.as_bytes()[0].is_ascii_alphanumeric() => {
                vk = Some(s.as_bytes()[0] as u32);
            }
            _ => return Err(format!("不支持的按键: {raw}")),
        }
    }

    let Some(code) = vk else {
        return Err(format!("热键缺少主键: {trimmed}"));
    };
    Ok(HotkeySpec {
        modifiers: mods,
        vk: code,
    })
}

/// 后端生命周期状态迁移守卫：避免“启动中”或“已就绪”时重复拉起第二个子进程（修复 H5）。
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LifecyclePhase {
    Idle,
    Preparing,
    Starting,
    Ready,
    Failed,
}

pub fn can_begin_start(phase: LifecyclePhase) -> bool {
    matches!(phase, LifecyclePhase::Idle | LifecyclePhase::Failed)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn theme_defaults_to_light_on_unknown() {
        assert!(!is_dark_theme(None));
        assert!(!is_dark_theme(Some("")));
        assert!(!is_dark_theme(Some("typo")));
        assert!(!is_dark_theme(Some("light")));
        assert!(is_dark_theme(Some("dark")));
        assert!(is_dark_theme(Some(" DARK ")));
    }

    #[test]
    fn rgb_parse_never_panics_on_bad_input() {
        assert_eq!(parse_rgb_safe("#0a0e13"), (10, 14, 19));
        assert_eq!(parse_rgb_safe("eef2f7"), (238, 242, 247));
        assert_eq!(parse_rgb_safe(""), (238, 242, 247));
        assert_eq!(parse_rgb_safe("#12"), (238, 242, 247));
        assert_eq!(parse_rgb_safe("中文字体测试"), (238, 242, 247));
        assert_eq!(parse_rgb_safe("#zzzzzz"), (238, 242, 247));
    }

    #[test]
    fn hotkey_spec_parses_standard_and_special_keys() {
        let f9 = parse_hotkey_spec("Ctrl+Alt+F9").unwrap();
        assert_eq!(f9.modifiers, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT);
        assert_eq!(f9.vk, 0x78);

        let ins = parse_hotkey_spec("Shift+Insert").unwrap();
        assert_eq!(ins.modifiers, MOD_SHIFT | MOD_NOREPEAT);
        assert_eq!(ins.vk, 0x2D);

        assert!(parse_hotkey_spec("").is_err());
        assert!(parse_hotkey_spec("Ctrl+Alt").is_err());
        assert!(parse_hotkey_spec("Ctrl+F25").is_err());
        assert!(parse_hotkey_spec("Ctrl+UnknownKey").is_err());
    }

    #[test]
    fn start_guard_blocks_concurrent_starts() {
        assert!(can_begin_start(LifecyclePhase::Idle));
        assert!(can_begin_start(LifecyclePhase::Failed));
        assert!(!can_begin_start(LifecyclePhase::Preparing));
        assert!(!can_begin_start(LifecyclePhase::Starting));
        assert!(!can_begin_start(LifecyclePhase::Ready));
    }
}
