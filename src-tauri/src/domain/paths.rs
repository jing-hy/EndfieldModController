// SPDX-License-Identifier: AGPL-3.0-only
//! 纯路径安全、Mod 库护栏、长路径预检与容错解析规则（零 IO / 零 OS）。

use serde::Serialize;
use serde_json::Value;
use std::path::{Component, Path, PathBuf};

/// Windows MAX_PATH 是 260（含结尾 NUL），实际可用 259 字符。
pub const MAX_PATH_CHARS: usize = 259;
pub const EXTENDED_PREFIX: &str = r"\\?\";

/// 将 `sha256:xxxx` / 大小写混杂的期望值规范成纯小写十六进制。
pub fn norm_sha256(value: &str) -> String {
    let trimmed = value.trim();
    let lower = trimmed.to_ascii_lowercase();
    if let Some(rest) = lower.strip_prefix("sha256:") {
        rest.trim().to_string()
    } else {
        lower
    }
}

/// 将外部相对路径（压缩包成员名 / 远端文件名）安全地拼到 `root` 下。
/// 拒绝空串、绝对路径、UNC、盘符及任何 `..` 分段。
pub fn safe_join(root: &Path, relative: &str) -> Option<PathBuf> {
    let text = relative.replace('\\', "/");
    let trimmed = text.trim();
    if trimmed.is_empty() {
        return None;
    }
    if trimmed.starts_with('/') {
        return None;
    }
    let bytes = trimmed.as_bytes();
    if bytes.len() > 1 && bytes[1] == b':' {
        return None;
    }

    let mut target = root.to_path_buf();
    let mut added = false;
    for part in trimmed.split('/') {
        if part.is_empty() || part == "." {
            continue;
        }
        if part == ".." {
            return None;
        }
        target.push(part);
        added = true;
    }
    if added {
        Some(target)
    } else {
        None
    }
}

/// 词法规范化路径（消除 `.` / `..` 并统一分隔符小写，不触碰文件系统）。
fn lexical_normalize(path: &Path) -> Vec<String> {
    let raw = path.to_string_lossy();
    let stripped = raw.strip_prefix(EXTENDED_PREFIX).unwrap_or(&raw);
    let unified = stripped.replace('\\', "/");
    let mut parts: Vec<String> = Vec::new();
    for seg in unified.split('/') {
        if seg.is_empty() || seg == "." {
            continue;
        }
        if seg == ".." {
            if parts.len() > 1 || (parts.len() == 1 && !parts[0].ends_with(':')) {
                parts.pop();
            }
            continue;
        }
        parts.push(seg.to_ascii_lowercase());
    }
    parts
}

/// 判定 `target` 是否在 `root` 内（含相等），避免字符串前缀陷阱（`foo` vs `foobar`）。
pub fn is_within(root: &Path, target: &Path) -> bool {
    let r = lexical_normalize(root);
    let t = lexical_normalize(target);
    if r.is_empty() || t.len() < r.len() {
        return false;
    }
    t[..r.len()] == r[..]
}

/// Mod 库护栏：返回 `""` 表示安全，否则返回危险原因。
/// 三种危险均禁止：目标就是库本身、目标在库内、目标是库的上级目录。
pub fn library_conflict(library_root: Option<&Path>, target: Option<&Path>) -> String {
    let (Some(lib_raw), Some(tgt_raw)) = (library_root, target) else {
        return String::new();
    };
    let lib = lexical_normalize(lib_raw);
    let tgt = lexical_normalize(tgt_raw);
    if lib.is_empty() || tgt.is_empty() {
        return String::new();
    }
    if lib == tgt {
        return format!("目标就是 Mod 库本身（{}）", lib_raw.display());
    }
    if tgt.len() > lib.len() && tgt[..lib.len()] == lib[..] {
        return format!("目标在 Mod 库内（{}）", tgt_raw.display());
    }
    if lib.len() > tgt.len() && lib[..tgt.len()] == tgt[..] {
        return format!(
            "目标是 Mod 库的上级目录（{} 包含了 {}）",
            tgt_raw.display(),
            lib_raw.display()
        );
    }
    String::new()
}

pub fn is_library_safe(library_root: Option<&Path>, target: Option<&Path>) -> bool {
    library_conflict(library_root, target).is_empty()
}

/// 给绝对 Windows 路径加上 `\\?\` 前缀（已带前缀 / 含 NUL / 相对路径则原样返回）。
pub fn extended_prefix(path: &str) -> String {
    if path.is_empty() || path.contains('\0') || path.starts_with(EXTENDED_PREFIX) {
        return path.to_string();
    }
    let normalized = path.replace('/', "\\");
    if normalized.starts_with(r"\\") {
        return format!(r"\\?\UNC\{}", &normalized[2..]);
    }
    let is_drive_abs = {
        let b = normalized.as_bytes();
        b.len() >= 3 && b[0].is_ascii_alphabetic() && b[1] == b':' && b[2] == b'\\'
    };
    if is_drive_abs || matches!(Path::new(&normalized).components().next(), Some(Component::Prefix(_))) {
        format!(r"\\?\{normalized}")
    } else {
        path.to_string()
    }
}

/// 按 Windows 口径计算路径字符长度（统一成反斜杠、剥离 `\\?\` 前缀）。
pub fn path_length(path: &Path) -> usize {
    let text = path.to_string_lossy();
    let stripped = text.strip_prefix(EXTENDED_PREFIX).unwrap_or(&text);
    stripped.replace('/', "\\").chars().count()
}

#[allow(dead_code)] // Batch 2/3 解压与落盘预检使用
pub fn is_too_long(path: &Path, limit: usize) -> bool {
    path_length(path) > limit
}

#[derive(Debug, Clone, Serialize)]
pub struct LengthVerdict {
    pub too_long: Vec<(String, usize)>,
    pub worst: usize,
    pub limit: usize,
    pub dest_len: usize,
}

/// 解压前预判 `dest` 下解出 `members` 是否会触发 Windows 长路径上限。
pub fn check_lengths(dest: &Path, members: &[&str], limit: usize) -> LengthVerdict {
    let dest_len = path_length(dest);
    let mut worst = dest_len;
    let mut too_long: Vec<(String, usize)> = Vec::new();
    for member in members {
        let cleaned = member.replace('/', "\\").replace("\\\\", "\\");
        let total = dest_len + 1 + cleaned.chars().count();
        if total > worst {
            worst = total;
        }
        if total > limit {
            too_long.push(((*member).to_string(), total));
        }
    }
    too_long.sort_by(|a, b| b.1.cmp(&a.1));
    LengthVerdict {
        too_long,
        worst,
        limit,
        dest_len,
    }
}

/// 容忍前置杂质（如 PHP Warning）的 JSON 解析。
pub fn loads_tolerant(text: &str) -> Result<Value, String> {
    if let Ok(v) = serde_json::from_str::<Value>(text) {
        return Ok(v);
    }
    for (idx, ch) in text.char_indices() {
        if ch != '{' && ch != '[' {
            continue;
        }
        let mut de = serde_json::Deserializer::from_str(&text[idx..]).into_iter::<Value>();
        if let Some(Ok(v)) = de.next() {
            return Ok(v);
        }
    }
    Err("响应里没有可解析的 JSON".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn norm_sha256_strips_prefix_and_lowercases() {
        assert_eq!(norm_sha256("SHA256: AbCd1234 "), "abcd1234");
        assert_eq!(norm_sha256("deadbeef"), "deadbeef");
    }

    #[test]
    fn safe_join_blocks_traversal_and_absolute_paths() {
        let root = Path::new(r"C:\lib");
        assert_eq!(
            safe_join(root, r"mod_a\sub\file.ini"),
            Some(PathBuf::from(r"C:\lib").join("mod_a").join("sub").join("file.ini"))
        );
        assert_eq!(safe_join(root, ""), None);
        assert_eq!(safe_join(root, "/etc/passwd"), None);
        assert_eq!(safe_join(root, r"\\server\share\a"), None);
        assert_eq!(safe_join(root, r"C:\Windows\x"), None);
        assert_eq!(safe_join(root, r"..\foobar\x.ini"), None);
        assert_eq!(safe_join(root, r"a\..\..\b"), None);
    }

    #[test]
    fn is_within_avoids_string_prefix_bug() {
        assert!(is_within(Path::new(r"C:\lib\foo"), Path::new(r"C:\lib\foo\bar")));
        assert!(is_within(Path::new(r"C:\lib\foo"), Path::new(r"C:\lib\foo")));
        assert!(!is_within(Path::new(r"C:\lib\foo"), Path::new(r"C:\lib\foobar")));
        assert!(!is_within(Path::new(r"C:\lib\foo"), Path::new(r"C:\lib\foo\..\bar")));
    }

    #[test]
    fn library_conflict_detects_all_three_dangers() {
        let lib = Path::new(r"D:\EMC\library");
        assert!(!is_library_safe(Some(lib), Some(Path::new(r"D:\EMC\library"))));
        assert!(!is_library_safe(Some(lib), Some(Path::new(r"D:\EMC\library\mod1"))));
        assert!(!is_library_safe(Some(lib), Some(Path::new(r"D:\EMC"))));
        assert!(is_library_safe(Some(lib), Some(Path::new(r"D:\EMC\staging"))));
        assert!(is_library_safe(Some(lib), Some(Path::new(r"D:\EMC\library_bak"))));
    }

    #[test]
    fn extended_prefix_and_check_lengths_work() {
        assert_eq!(extended_prefix(r"C:\a\b"), r"\\?\C:\a\b");
        assert_eq!(extended_prefix(r"\\?\C:\a\b"), r"\\?\C:\a\b");
        assert_eq!(extended_prefix(r"\\srv\share\a"), r"\\?\UNC\srv\share\a");
        assert_eq!(extended_prefix(r"relative\a"), r"relative\a");

        let dest_str = "a".repeat(240);
        let dest = Path::new(&dest_str);
        let v = check_lengths(dest, &["short.ini", "very_long_filename_123456.ini"], MAX_PATH_CHARS);
        assert_eq!(v.too_long.len(), 1);
        assert_eq!(v.too_long[0].0, "very_long_filename_123456.ini");
    }

    #[test]
    fn loads_tolerant_skips_php_warning_prefix() {
        let raw = "Warning: Undefined array key \"oneclick\" in /x.php on line 87\n{\"_idRow\": 690864}";
        let v = loads_tolerant(raw).expect("should parse json after warning");
        assert_eq!(v.get("_idRow").and_then(Value::as_u64), Some(690864));
        assert!(loads_tolerant("plain text only").is_err());
    }
}
