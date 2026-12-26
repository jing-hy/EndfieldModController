// SPDX-License-Identifier: AGPL-3.0-only
//! 内嵌后端包（`EMCBNDL1`）探测、轻量指纹、解压复用与过期缓存清理。

use std::fs::{self, File};
use std::io::{Cursor, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

pub const OVERLAY_MAGIC: &[u8; 8] = b"EMCBNDL1";
pub const OVERLAY_FOOTER_LEN: u64 = 16;
pub const BACKEND_ARCHIVE_NAME: &str = "backend-bundle.zip";
pub const BACKEND_EXE_NAME: &str = "emc-backend.exe";
pub const READY_MARKER: &str = ".ready";
pub const SAMPLE_WINDOW_BYTES: u64 = 64 * 1024;
pub const STALE_CACHE_MAX_AGE: Duration = Duration::from_secs(3600);

pub fn read_overlay_range(exe_path: &Path) -> Result<Option<(u64, u64)>, String> {
    let mut file = File::open(exe_path).map_err(|e| format!("无法打开主程序: {e}"))?;
    let file_len = file
        .metadata()
        .map_err(|e| format!("无法读取主程序信息: {e}"))?
        .len();
    if file_len < OVERLAY_FOOTER_LEN {
        return Ok(None);
    }
    file.seek(SeekFrom::End(-(OVERLAY_FOOTER_LEN as i64)))
        .map_err(|e| format!("定位内嵌包失败: {e}"))?;
    let mut footer = [0u8; 16];
    file.read_exact(&mut footer)
        .map_err(|e| format!("读取内嵌包尾标失败: {e}"))?;
    if &footer[8..16] != OVERLAY_MAGIC {
        return Ok(None);
    }
    let zip_len = u64::from_le_bytes(footer[0..8].try_into().unwrap());
    if zip_len == 0 || zip_len + OVERLAY_FOOTER_LEN > file_len {
        return Err("内嵌后端包尾标长度异常".into());
    }
    let zip_offset = file_len - OVERLAY_FOOTER_LEN - zip_len;
    Ok(Some((zip_offset, zip_len)))
}

/// 轻量头尾采样指纹（首尾各 64 KB + 长度），避免冷启动全量读几十 MB。
pub fn light_overlay_fingerprint(
    exe_path: &Path,
    zip_offset: u64,
    zip_len: u64,
) -> Result<u64, String> {
    let mut file = File::open(exe_path).map_err(|e| format!("无法打开主程序: {e}"))?;
    let mut hash: u64 = 0xcbf29ce484222325;
    fnv_update(&mut hash, &zip_len.to_le_bytes());

    let head_len = zip_len.min(SAMPLE_WINDOW_BYTES) as usize;
    let mut buf = vec![0u8; head_len];
    file.seek(SeekFrom::Start(zip_offset))
        .map_err(|e| format!("定位内嵌包头部失败: {e}"))?;
    file.read_exact(&mut buf)
        .map_err(|e| format!("读取内嵌包头部失败: {e}"))?;
    fnv_update(&mut hash, &buf);

    if zip_len > SAMPLE_WINDOW_BYTES {
        let tail_len = (zip_len - SAMPLE_WINDOW_BYTES).min(SAMPLE_WINDOW_BYTES) as usize;
        let tail_offset = zip_offset + zip_len - tail_len as u64;
        buf.resize(tail_len, 0);
        file.seek(SeekFrom::Start(tail_offset))
            .map_err(|e| format!("定位内嵌包尾部失败: {e}"))?;
        file.read_exact(&mut buf)
            .map_err(|e| format!("读取内嵌包尾部失败: {e}"))?;
        fnv_update(&mut hash, &buf);
    }
    Ok(hash)
}

/// 检测并释放当前 exe 尾部的内嵌后端包。
pub fn ensure_embedded_overlay_backend<F>(
    exe_path: &Path,
    on_preparing: F,
) -> Result<Option<PathBuf>, String>
where
    F: FnOnce(),
{
    let Some((zip_offset, zip_len)) = read_overlay_range(exe_path)? else {
        return Ok(None);
    };
    let exe_stem = exe_path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("emc")
        .to_lowercase();
    let edition_tag = if exe_stem.contains("lite") { "lite" } else { "full" };

    let fingerprint = light_overlay_fingerprint(exe_path, zip_offset, zip_len)?;
    let tag = format!("{edition_tag}-v{}-{fingerprint:016x}", env!("CARGO_PKG_VERSION"));
    let cache_root = cache_root()?;

    if let Some(existing) = find_ready_backend(&cache_root, &tag) {
        spawn_cache_cleanup(cache_root, tag);
        return Ok(Some(existing));
    }

    on_preparing();
    let mut file = File::open(exe_path).map_err(|e| format!("无法打开主程序: {e}"))?;
    file.seek(SeekFrom::Start(zip_offset))
        .map_err(|e| format!("定位内嵌包数据失败: {e}"))?;
    let mut zip_bytes = Vec::with_capacity(zip_len as usize);
    file.take(zip_len)
        .read_to_end(&mut zip_bytes)
        .map_err(|e| format!("读取内嵌包数据失败: {e}"))?;

    let backend_exe = extract_zip_into(&cache_root, Cursor::new(zip_bytes), &tag)?;
    spawn_cache_cleanup(cache_root, tag);
    Ok(Some(backend_exe))
}

/// 备用路径：从同级 `backend-bundle.zip` 解压到缓存目录。
pub fn ensure_cached_backend_file<F>(
    archive_path: &Path,
    on_preparing: F,
) -> Result<PathBuf, String>
where
    F: FnOnce(),
{
    let size = fs::metadata(archive_path).map(|m| m.len()).unwrap_or(0);
    let tag = format!("ext-v{}-{size}", env!("CARGO_PKG_VERSION"));
    let cache_root = cache_root()?;
    if let Some(existing) = find_ready_backend(&cache_root, &tag) {
        spawn_cache_cleanup(cache_root, tag);
        return Ok(existing);
    }
    on_preparing();
    let file = File::open(archive_path).map_err(|e| format!("无法打开后端包: {e}"))?;
    let exe = extract_zip_into(&cache_root, file, &tag)?;
    spawn_cache_cleanup(cache_root, tag);
    Ok(exe)
}

pub fn cache_root() -> Result<PathBuf, String> {
    let local_app_data = std::env::var_os("LOCALAPPDATA")
        .map(PathBuf::from)
        .ok_or_else(|| "无法定位系统 LOCALAPPDATA 目录".to_string())?;
    Ok(local_app_data.join("EndfieldModController").join("backend"))
}

pub fn spawn_cache_cleanup(cache_root: PathBuf, active_tag: String) {
    std::thread::Builder::new()
        .name("emc-cache-cleanup".into())
        .spawn(move || {
            cleanup_stale_caches(&cache_root, &active_tag, STALE_CACHE_MAX_AGE);
        })
        .ok();
}

pub fn cleanup_stale_caches(cache_root: &Path, active_tag: &str, max_age: Duration) {
    let Ok(entries) = fs::read_dir(cache_root) else {
        return;
    };
    let active_tmp_prefix = format!("{active_tag}.tmp-");
    let now = SystemTime::now();
    for entry in entries.flatten() {
        let path = entry.path();
        if !path.is_dir() {
            continue;
        }
        let name = entry.file_name();
        let Some(name_str) = name.to_str() else {
            continue;
        };
        if name_str == active_tag || name_str.starts_with(&active_tmp_prefix) {
            continue;
        }
        let modified = entry.metadata().and_then(|m| m.modified()).unwrap_or(now);
        if now.duration_since(modified).unwrap_or(Duration::ZERO) >= max_age {
            let _ = fs::remove_dir_all(&path);
        }
    }
}

pub fn find_ready_backend(cache_root: &Path, tag: &str) -> Option<PathBuf> {
    let target_dir = cache_root.join(tag);
    let marker = target_dir.join(READY_MARKER);
    let backend_exe = target_dir.join(BACKEND_EXE_NAME);
    if marker.is_file() && backend_exe.is_file() {
        return Some(backend_exe);
    }
    let prefix = format!("{tag}.tmp-");
    if let Ok(entries) = fs::read_dir(cache_root) {
        for entry in entries.flatten() {
            let name = entry.file_name();
            let Some(name_str) = name.to_str() else { continue };
            if !name_str.starts_with(&prefix) {
                continue;
            }
            let dir = entry.path();
            let exe = dir.join(BACKEND_EXE_NAME);
            if dir.join(READY_MARKER).is_file() && exe.is_file() {
                return Some(exe);
            }
        }
    }
    None
}

pub fn extract_zip_into<R: Read + Seek>(
    cache_root: &Path,
    reader: R,
    tag: &str,
) -> Result<PathBuf, String> {
    if let Some(existing) = find_ready_backend(cache_root, tag) {
        return Ok(existing);
    }

    let target_dir = cache_root.join(tag);
    fs::create_dir_all(cache_root).map_err(|e| format!("无法创建缓存目录: {e}"))?;
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0);
    let staging_dir = cache_root.join(format!("{tag}.tmp-{}-{nonce}", std::process::id()));
    if staging_dir.exists() {
        let _ = fs::remove_dir_all(&staging_dir);
    }
    fs::create_dir_all(&staging_dir).map_err(|e| format!("无法创建临时解压目录: {e}"))?;

    let mut zip = zip::ZipArchive::new(reader).map_err(|e| format!("后端包格式无效: {e}"))?;
    for i in 0..zip.len() {
        let mut entry = zip
            .by_index(i)
            .map_err(|e| format!("读取后端包条目失败: {e}"))?;
        let out_path = match entry.enclosed_name() {
            Some(p) => staging_dir.join(p),
            None => continue,
        };
        let is_dir = entry.is_dir() || entry.name().ends_with('/') || entry.name().ends_with('\\');
        if is_dir {
            fs::create_dir_all(&out_path).map_err(|e| format!("创建目录失败: {e}"))?;
        } else {
            if let Some(parent) = out_path.parent() {
                fs::create_dir_all(parent).map_err(|e| format!("创建父目录失败: {e}"))?;
            }
            let mut outfile =
                File::create(&out_path).map_err(|e| format!("写入文件失败: {e}"))?;
            std::io::copy(&mut entry, &mut outfile).map_err(|e| format!("解压文件失败: {e}"))?;
            let _ = outfile.flush();
            drop(outfile);
        }
    }

    let staging_exe = staging_dir.join(BACKEND_EXE_NAME);
    if !staging_exe.is_file() {
        let _ = fs::remove_dir_all(&staging_dir);
        return Err(format!("后端包缺少 {BACKEND_EXE_NAME}"));
    }

    let mut ready_file = File::create(staging_dir.join(READY_MARKER))
        .map_err(|e| format!("写入就绪标记失败: {e}"))?;
    let _ = writeln!(ready_file, "ok");
    let _ = ready_file.flush();
    drop(ready_file);

    let mut last_err = None;
    for attempt in 0..10 {
        if let Some(existing) = find_ready_backend(cache_root, tag) {
            if !existing.starts_with(&staging_dir) {
                let _ = fs::remove_dir_all(&staging_dir);
                return Ok(existing);
            }
        }
        if target_dir.exists() {
            if target_dir.join(READY_MARKER).is_file()
                && target_dir.join(BACKEND_EXE_NAME).is_file()
            {
                let _ = fs::remove_dir_all(&staging_dir);
                return Ok(target_dir.join(BACKEND_EXE_NAME));
            }
            let _ = fs::remove_dir_all(&target_dir);
        }
        match fs::rename(&staging_dir, &target_dir) {
            Ok(()) => return Ok(target_dir.join(BACKEND_EXE_NAME)),
            Err(err) => {
                last_err = Some(err);
                let wait_ms = ((attempt + 1) * 120).min(500);
                std::thread::sleep(Duration::from_millis(wait_ms));
            }
        }
    }

    if staging_exe.is_file() && staging_dir.join(READY_MARKER).is_file() {
        return Ok(staging_exe);
    }

    Err(format!(
        "切换缓存目录失败: {}",
        last_err
            .map(|e| e.to_string())
            .unwrap_or_else(|| "未知错误".into())
    ))
}

fn fnv_update(hash: &mut u64, bytes: &[u8]) {
    for b in bytes {
        *hash ^= *b as u64;
        *hash = hash.wrapping_mul(0x100000001b3);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use zip::write::SimpleFileOptions;

    fn make_test_zip() -> Vec<u8> {
        let mut buf = Cursor::new(Vec::new());
        {
            let mut zw = zip::ZipWriter::new(&mut buf);
            zw.start_file(BACKEND_EXE_NAME, SimpleFileOptions::default())
                .unwrap();
            zw.write_all(b"MZ-fake-backend").unwrap();
            zw.finish().unwrap();
        }
        buf.into_inner()
    }

    #[test]
    fn extract_and_reuse_cache() {
        let tmp = std::env::temp_dir().join(format!("emc-cache-test-{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        let data = make_test_zip();

        let first =
            extract_zip_into(&tmp, Cursor::new(data.clone()), "lite-test").expect("first extract");
        assert!(first.is_file());
        assert!(first.parent().unwrap().join(READY_MARKER).is_file());

        let second = extract_zip_into(&tmp, Cursor::new(data), "lite-test").expect("second reuse");
        assert_eq!(first, second);

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn find_ready_backend_reuses_tmp_fallback_dir() {
        let tmp = std::env::temp_dir().join(format!("emc-tmp-reuse-{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        let fallback_dir = tmp.join("lite-v2.tmp-999");
        fs::create_dir_all(&fallback_dir).unwrap();
        fs::write(fallback_dir.join(BACKEND_EXE_NAME), b"MZ").unwrap();
        fs::write(fallback_dir.join(READY_MARKER), b"ok\n").unwrap();

        let found = find_ready_backend(&tmp, "lite-v2");
        assert_eq!(found, Some(fallback_dir.join(BACKEND_EXE_NAME)));

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn cleanup_stale_caches_keeps_active_dir() {
        let tmp = std::env::temp_dir().join(format!("emc-cleanup-test-{}", std::process::id()));
        let _ = fs::remove_dir_all(&tmp);
        let active = tmp.join("full-v2-active");
        let old = tmp.join("full-v2-old");
        fs::create_dir_all(&active).unwrap();
        fs::create_dir_all(&old).unwrap();

        cleanup_stale_caches(&tmp, "full-v2-active", Duration::ZERO);
        assert!(active.is_dir());
        assert!(!old.exists());

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn light_fingerprint_changes_with_payload() {
        let tmp = std::env::temp_dir().join(format!("emc-fp-test-{}", std::process::id()));
        fs::write(&tmp, b"hello-world-zip-bytes").unwrap();
        let h1 = light_overlay_fingerprint(&tmp, 0, 10).unwrap();
        let h2 = light_overlay_fingerprint(&tmp, 5, 10).unwrap();
        assert_ne!(h1, h2);
        let _ = fs::remove_file(&tmp);
    }
}
