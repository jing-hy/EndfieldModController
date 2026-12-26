// SPDX-License-Identifier: AGPL-3.0-only
//! 基础文件原语：原子写（重试+换名）、流式 SHA-256、容错编码读取、双厂商 LocalLow 候选。

use crate::domain::ports::FilePort;
use sha2::{Digest, Sha256};
use std::fs::{self, File};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::time::Duration;

#[allow(dead_code)] // Batch 5 日志/崩溃诊断直读使用
pub const ENDFIELD_VENDORS: &[&str] = &["Hypergryph", "Gryphline"];
const ATOMIC_ATTEMPTS: usize = 6;

/// 游戏自己的 LocalLow 目录候选（存在的排前面）。
#[allow(dead_code)] // Batch 5 日志/崩溃诊断直读使用
pub fn endfield_local_low_dirs() -> Vec<PathBuf> {
    let profile = std::env::var_os("USERPROFILE")
        .map(PathBuf::from)
        .unwrap_or_default();
    let base = profile.join("AppData").join("LocalLow");
    let mut dirs: Vec<PathBuf> = ENDFIELD_VENDORS
        .iter()
        .map(|v| base.join(v).join("Endfield"))
        .collect();
    dirs.sort_by(|a, b| (!a.is_dir(), a).cmp(&(!b.is_dir(), b)));
    dirs
}

/// 分块流式计算文件 SHA-256（小写十六进制）。
pub fn sha256_file(path: &Path) -> Result<String, String> {
    let mut file = File::open(path).map_err(|e| format!("打开文件失败: {e}"))?;
    let mut hasher = Sha256::new();
    let mut buf = vec![0u8; 1 << 20];
    loop {
        let n = file.read(&mut buf).map_err(|e| format!("读取文件失败: {e}"))?;
        if n == 0 {
            break;
        }
        hasher.update(&buf[..n]);
    }
    let digest = hasher.finalize();
    Ok(digest.iter().map(|b| format!("{b:02x}")).collect())
}

/// 返回一个不会覆盖已有文件的相邻路径。
pub fn unique_sibling(path: &Path) -> PathBuf {
    if !path.exists() {
        return path.to_path_buf();
    }
    let name = path
        .file_name()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "file".into());
    for i in 1..1000 {
        let candidate = path.with_file_name(format!("{name}-{i}"));
        if !candidate.exists() {
            return candidate;
        }
    }
    path.with_file_name(format!("{name}-{}", std::process::id()))
}

fn tmp_path(path: &Path, attempt: usize) -> PathBuf {
    let name = path
        .file_name()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "file".into());
    path.with_file_name(format!("{name}.mc-tmp-{}-{attempt}", std::process::id()))
}

/// 原子写字节：带 PID + 重试序号临时名、6 次线性退避（150~900 ms），可选 `.bak` 备份。
pub fn write_bytes_atomic(path: &Path, data: &[u8], backup: bool) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("创建目录失败: {e}"))?;
    }
    if backup && path.is_file() {
        let bak_name = format!(
            "{}.bak",
            path.file_name()
                .map(|s| s.to_string_lossy().to_string())
                .unwrap_or_default()
        );
        let bak = unique_sibling(&path.with_file_name(bak_name));
        fs::copy(path, bak).map_err(|e| format!("创建备份失败: {e}"))?;
    }

    let mut last_err: Option<std::io::Error> = None;
    for attempt in 0..ATOMIC_ATTEMPTS {
        let tmp = tmp_path(path, attempt);
        let step = (|| -> std::io::Result<()> {
            fs::write(&tmp, data)?;
            fs::rename(&tmp, path)?;
            Ok(())
        })();
        match step {
            Ok(()) => return Ok(()),
            Err(err) => {
                last_err = Some(err);
                let _ = fs::remove_file(&tmp);
                if attempt + 1 < ATOMIC_ATTEMPTS {
                    std::thread::sleep(Duration::from_millis(150 * (attempt as u64 + 1)));
                }
            }
        }
    }
    Err(format!(
        "原子写入失败: {}",
        last_err
            .map(|e| e.to_string())
            .unwrap_or_else(|| "未知错误".into())
    ))
}

pub fn write_text_atomic(path: &Path, text: &str, backup: bool) -> Result<(), String> {
    write_bytes_atomic(path, text.as_bytes(), backup)
}

#[cfg(target_os = "windows")]
fn decode_codepage_strict(bytes: &[u8], codepage: u32) -> Option<String> {
    const MB_ERR_INVALID_CHARS: u32 = 0x0000_0008;
    #[link(name = "kernel32")]
    extern "system" {
        fn MultiByteToWideChar(
            code_page: u32,
            dw_flags: u32,
            lp_multi_byte_str: *const u8,
            cb_multi_byte: i32,
            lp_wide_char_str: *mut u16,
            cch_wide_char: i32,
        ) -> i32;
    }
    if bytes.is_empty() {
        return Some(String::new());
    }
    unsafe {
        let len = MultiByteToWideChar(
            codepage,
            MB_ERR_INVALID_CHARS,
            bytes.as_ptr(),
            bytes.len() as i32,
            std::ptr::null_mut(),
            0,
        );
        if len <= 0 {
            return None;
        }
        let mut wide = vec![0u16; len as usize];
        let written = MultiByteToWideChar(
            codepage,
            MB_ERR_INVALID_CHARS,
            bytes.as_ptr(),
            bytes.len() as i32,
            wide.as_mut_ptr(),
            len,
        );
        if written <= 0 {
            return None;
        }
        String::from_utf16(&wide[..written as usize]).ok()
    }
}

/// 容错解码文本：UTF-8-BOM → UTF-8 → GBK (936) → Shift-JIS/CP932 (932) → Latin-1。
pub fn decode_text_tolerant(raw: &[u8]) -> String {
    if let Some(rest) = raw.strip_prefix(&[0xEF, 0xBB, 0xBF]) {
        if let Ok(s) = std::str::from_utf8(rest) {
            return s.to_string();
        }
    }
    if let Ok(s) = std::str::from_utf8(raw) {
        return s.to_string();
    }
    #[cfg(target_os = "windows")]
    {
        if let Some(s) = decode_codepage_strict(raw, 936) {
            return s;
        }
        if let Some(s) = decode_codepage_strict(raw, 932) {
            return s;
        }
    }
    raw.iter().map(|&b| b as char).collect()
}

pub fn read_text_tolerant(path: &Path) -> Result<String, String> {
    let raw = fs::read(path).map_err(|e| format!("读取文件失败: {e}"))?;
    Ok(decode_text_tolerant(&raw))
}

/// 真实文件系统适配器。
pub struct FsAdapter;

impl FilePort for FsAdapter {
    fn is_file(&self, path: &Path) -> bool {
        path.is_file()
    }

    fn read_text_tolerant(&self, path: &Path) -> Result<String, String> {
        read_text_tolerant(path)
    }

    fn write_text_atomic(&self, path: &Path, text: &str) -> Result<(), String> {
        write_text_atomic(path, text, false)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn atomic_write_and_sha256_roundtrip() {
        let tmp = std::env::temp_dir().join(format!("emc-fs-prim-{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        let target = tmp.join("sample.txt");

        write_text_atomic(&target, "hello", false).unwrap();
        assert_eq!(fs::read_to_string(&target).unwrap(), "hello");
        // SHA-256("hello")
        assert_eq!(
            sha256_file(&target).unwrap(),
            "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
        );

        write_text_atomic(&target, "world", true).unwrap();
        assert!(tmp.join("sample.txt.bak").is_file());
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn decode_tolerant_handles_bom_and_gbk() {
        let bom_utf8 = b"\xEF\xBB\xBFhello";
        assert_eq!(decode_text_tolerant(bom_utf8), "hello");

        #[cfg(target_os = "windows")]
        {
            // "暗色" in GBK
            let gbk = [0xB0u8, 0xB5, 0xC9, 0xAB];
            assert_eq!(decode_text_tolerant(&gbk), "暗色");
        }
    }
}
