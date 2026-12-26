// SPDX-License-Identifier: AGPL-3.0-only
//! 设备与显卡信息的纯领域判断：CUDA 架构 (`sm`)、DLSS5 支持判据与系统版本纠正。

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct DisplayAdapter {
    pub name: String,
    pub driver: String,
    pub memory_mb: u64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub vendor: Option<String>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct RawSystemInfo {
    pub cpu: String,
    pub cpu_cores: usize,
    pub memory_mb: u64,
    pub os_name: String,
    pub os_version: String,
    pub os_build: String,
    pub adapters: Vec<DisplayAdapter>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RtxCardInfo {
    pub name: String,
    pub sm: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DeviceInfoReport {
    pub cpu: String,
    pub cpu_cores: usize,
    pub memory_mb: u64,
    pub os_name: String,
    pub os_version: String,
    pub os_build: String,
    pub os_text: String,
    pub adapters: Vec<DisplayAdapter>,
    pub has_nvidia: bool,
    pub has_rtx: bool,
    pub has_gtx: bool,
    pub dlss5_cards: Vec<RtxCardInfo>,
    pub dlss5_sm: Option<u32>,
    pub dlss5_variant: String,
    pub dlss5_supported: bool,
    pub dlss5_reason: String,
}

/// 显卡名 → CUDA 架构号 (`sm`)。只回答架构是多少，不回答能不能用（GTX 16 系返回 75 但无 tensor core）。
pub fn nvidia_sm(name_lower: &str) -> Option<u32> {
    // 1. Ada 工作站卡：`RTX 2000 Ada` / `RTX 5000 Ada` -> sm_89
    if contains_word(name_lower, "ada") && extract_digits_after(name_lower, "rtx", 3, 4).is_some() {
        return Some(89);
    }
    // 2. Ampere 工作站卡：`RTX A2000`..`RTX A6000` -> sm_86
    if has_rtx_a_workstation(name_lower) {
        return Some(86);
    }
    // 3. Quadro RTX / TITAN RTX（Turing）-> sm_75
    if contains_pair(name_lower, "quadro", "rtx") || contains_pair(name_lower, "titan", "rtx") {
        return Some(75);
    }
    // 4. 消费级：RTX/GTX 后跟 3~4 位数字，取前两位判断代次
    let digits = extract_digits_after(name_lower, "rtx", 3, 4)
        .or_else(|| extract_digits_after(name_lower, "gtx", 3, 4))?;
    let series: u32 = digits[..2].parse().ok()?;
    match series {
        20 | 16 => Some(75),
        30 => Some(86),
        40 => Some(89),
        50 => Some(120),
        _ => None,
    }
}

pub fn sm_label(sm: u32) -> String {
    match sm {
        75 => "RTX 20 系（sm_75）".into(),
        86 => "RTX 30 系（sm_86）".into(),
        89 => "RTX 40 系（sm_89）".into(),
        120 => "RTX 50 系（sm_120）".into(),
        other => format!("sm_{other}"),
    }
}

/// 筛出有 tensor core 的 NVIDIA 卡（名含 `NVIDIA` 且含 `RTX`），按 `sm` 升序排列。
pub fn rtx_cards(adapters: &[DisplayAdapter]) -> Vec<RtxCardInfo> {
    let mut cards: Vec<RtxCardInfo> = Vec::new();
    for adapter in adapters {
        let low = adapter.name.to_ascii_lowercase();
        if !low.contains("nvidia") || !low.contains("rtx") {
            continue;
        }
        if let Some(sm) = nvidia_sm(&low) {
            cards.push(RtxCardInfo {
                name: adapter.name.clone(),
                sm,
            });
        }
    }
    cards.sort_by_key(|c| c.sm);
    cards
}

/// `sm` → 首选的 DLSS5 运行库变体（`official` / `rtx40` / `sf`）。
pub fn dlss5_runtime_variant(sm: Option<u32>) -> &'static str {
    match sm {
        None => "",
        Some(v) if v >= 120 => "official",
        Some(89) => "rtx40",
        Some(75 | 86) => "sf",
        Some(_) => "",
    }
}

/// 多卡机器按最高可用 RTX 架构判定 DLSS5 硬件前提。
pub fn dlss5_supported(adapters: &[DisplayAdapter]) -> (bool, String, String) {
    let nvidia: Vec<&str> = adapters
        .iter()
        .filter(|a| a.name.to_ascii_lowercase().contains("nvidia"))
        .map(|a| a.name.as_str())
        .collect();
    let gpu = if nvidia.is_empty() {
        "未检测到 NVIDIA 显卡".to_string()
    } else {
        nvidia.join("、")
    };
    if nvidia.is_empty() {
        return (
            false,
            gpu,
            "未检测到 NVIDIA 显卡（AMD / Intel / 核显 / 无独显）—— DLSS5 神经渲染需要 NVIDIA 运行库，属于硬件不支持".into(),
        );
    }
    let cards = rtx_cards(adapters);
    if cards.is_empty() {
        return (
            false,
            gpu.clone(),
            format!("检测到 NVIDIA 显卡但不是 RTX 系列（{gpu}）—— DLSS5 需要 tensor core（RTX 20 系及以上）"),
        );
    }
    let best = cards.last().unwrap();
    let variant = dlss5_runtime_variant(Some(best.sm));
    if cards.len() > 1 {
        let listing = cards
            .iter()
            .map(|c| format!("{}（{}）", c.name, sm_label(c.sm)))
            .collect::<Vec<_>>()
            .join("、");
        return (
            true,
            gpu,
            format!(
                "检测到多张显卡：{listing} —— 其中 {} 满足 DLSS5 的硬件前提，请让游戏用这张卡跑",
                best.name
            ),
        );
    }
    (
        true,
        gpu,
        format!(
            "{}（有 tensor core，满足 DLSS5 的硬件前提；运行库变体：{variant}）",
            sm_label(best.sm)
        ),
    )
}

/// 纠正 Windows 11 注册表 `ProductName` 仍写 `Windows 10` 的历史遗留。
pub fn format_os_text(os_name: &str, os_version: &str, os_build: &str) -> String {
    let mut name = os_name.trim().to_string();
    let version = os_version.trim();
    let build = os_build.trim();
    if let Some(major_build) = build.split('.').next().and_then(|s| s.parse::<u32>().ok()) {
        if major_build >= 22000 && name.starts_with("Windows 10") {
            name = format!("Windows 11{}", &name["Windows 10".len()..]);
        }
    }
    let main = [name.as_str(), version]
        .into_iter()
        .filter(|s| !s.is_empty())
        .collect::<Vec<_>>()
        .join(" ");
    if build.is_empty() {
        main
    } else {
        format!("{main} (build {build})")
    }
}

pub fn build_report(raw: RawSystemInfo) -> DeviceInfoReport {
    let joined = raw
        .adapters
        .iter()
        .map(|a| a.name.to_ascii_lowercase())
        .collect::<Vec<_>>()
        .join(" / ");
    let has_nvidia = raw
        .adapters
        .iter()
        .any(|a| a.name.to_ascii_lowercase().contains("nvidia"));
    let cards = rtx_cards(&raw.adapters);
    let dlss5_sm = cards.last().map(|c| c.sm);
    let dlss5_variant = dlss5_runtime_variant(dlss5_sm).to_string();
    let (supported, _gpu, reason) = dlss5_supported(&raw.adapters);
    let os_text = format_os_text(&raw.os_name, &raw.os_version, &raw.os_build);

    DeviceInfoReport {
        cpu: raw.cpu,
        cpu_cores: raw.cpu_cores,
        memory_mb: raw.memory_mb,
        os_name: raw.os_name,
        os_version: raw.os_version,
        os_build: raw.os_build,
        os_text,
        adapters: raw.adapters,
        has_nvidia,
        has_rtx: joined.contains("rtx"),
        has_gtx: joined.contains("gtx"),
        dlss5_cards: cards,
        dlss5_sm,
        dlss5_variant,
        dlss5_supported: supported,
        dlss5_reason: reason,
    }
}

fn contains_word(haystack: &str, word: &str) -> bool {
    let mut start = 0;
    while let Some(pos) = haystack[start..].find(word) {
        let abs = start + pos;
        let before_ok = abs == 0 || !haystack.as_bytes()[abs - 1].is_ascii_alphanumeric();
        let after = abs + word.len();
        let after_ok = after == haystack.len() || !haystack.as_bytes()[after].is_ascii_alphanumeric();
        if before_ok && after_ok {
            return true;
        }
        start = abs + 1;
    }
    false
}

fn contains_pair(haystack: &str, first: &str, second: &str) -> bool {
    if let Some(pos) = haystack.find(first) {
        let rest = &haystack[pos + first.len()..];
        let trimmed = rest.trim_start();
        return trimmed.starts_with(second);
    }
    false
}

fn extract_digits_after(haystack: &str, marker: &str, min_len: usize, max_len: usize) -> Option<String> {
    let mut search = haystack;
    while let Some(pos) = search.find(marker) {
        let after = search[pos + marker.len()..].trim_start();
        let digits: String = after.chars().take_while(|c| c.is_ascii_digit()).collect();
        if digits.len() >= min_len {
            return Some(digits.chars().take(max_len).collect());
        }
        search = &search[pos + marker.len()..];
    }
    None
}

fn has_rtx_a_workstation(haystack: &str) -> bool {
    let mut search = haystack;
    while let Some(pos) = search.find("rtx") {
        let after = search[pos + 3..].trim_start();
        if let Some(rest) = after.strip_prefix('a') {
            let digits: String = rest.chars().take_while(|c| c.is_ascii_digit()).collect();
            if (3..=4).contains(&digits.len()) {
                let end = digits.len();
                let next_ok = rest.len() == end || !rest.as_bytes()[end].is_ascii_alphanumeric();
                if next_ok {
                    return true;
                }
            }
        }
        search = &search[pos + 3..];
    }
    false
}

#[cfg(test)]
mod tests {
    use super::*;

    fn adapter(name: &str) -> DisplayAdapter {
        DisplayAdapter {
            name: name.into(),
            driver: "32.0.15".into(),
            memory_mb: 16384,
            vendor: Some("NVIDIA".into()),
        }
    }

    #[test]
    fn nvidia_sm_covers_workstation_consumer_and_gtx16() {
        assert_eq!(nvidia_sm("nvidia geforce rtx 5080"), Some(120));
        assert_eq!(nvidia_sm("nvidia geforce rtx 4060 laptop gpu"), Some(89));
        assert_eq!(nvidia_sm("nvidia geforce rtx 3070"), Some(86));
        assert_eq!(nvidia_sm("nvidia geforce rtx 2080 ti"), Some(75));
        assert_eq!(nvidia_sm("nvidia rtx 2000 ada generation"), Some(89));
        assert_eq!(nvidia_sm("nvidia rtx a4000"), Some(86));
        assert_eq!(nvidia_sm("nvidia quadro rtx 5000"), Some(75));
        assert_eq!(nvidia_sm("nvidia titan rtx"), Some(75));
        assert_eq!(nvidia_sm("nvidia geforce gtx 1660 super"), Some(75));
        assert_eq!(nvidia_sm("amd radeon rx 7900 xtx"), None);
    }

    #[test]
    fn multi_gpu_picks_highest_supported_card() {
        let gpus = vec![adapter("NVIDIA GeForce RTX 4060"), adapter("NVIDIA GeForce RTX 5080")];
        let (ok, _name, reason) = dlss5_supported(&gpus);
        assert!(ok);
        assert!(reason.contains("RTX 5080"));
        assert_eq!(rtx_cards(&gpus).last().unwrap().sm, 120);
    }

    #[test]
    fn gtx16_and_non_nvidia_are_rejected() {
        let (ok_gtx, _, _) = dlss5_supported(&[adapter("NVIDIA GeForce GTX 1660 Ti")]);
        assert!(!ok_gtx);
        let (ok_amd, _, _) = dlss5_supported(&[adapter("AMD Radeon RX 7800 XT")]);
        assert!(!ok_amd);
    }

    #[test]
    fn os_text_fixes_windows_11_product_name() {
        assert_eq!(
            format_os_text("Windows 10 Pro", "24H2", "26100.7309"),
            "Windows 11 Pro 24H2 (build 26100.7309)"
        );
        assert_eq!(
            format_os_text("Windows 10 Pro", "22H2", "19045.4000"),
            "Windows 10 Pro 22H2 (build 19045.4000)"
        );
    }
}
