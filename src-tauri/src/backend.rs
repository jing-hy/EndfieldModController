// SPDX-License-Identifier: AGPL-3.0-only
//! 受管 Python 后台生命周期与单 exe 首次释放复用。
//!
//! 打包形态（真·单 exe）：
//! - 主壳 exe 尾部附加 `[backend.zip][u64_le zip_len][8-byte magic "EMCBNDL1"]`；
//! - 首次运行 / 版本变更 / 直接拷贝到新机器时，原子解压到
//!   `%LOCALAPPDATA%\EndfieldModController\backend\<tag>\` 并写 `.ready` 标记；
//! - 后续启动直接复用缓存目录，零重复解压；
//! - 数据根 `EMC_DATA_ROOT` 始终指向用户 exe 所在目录，不污染用户目录也不依赖外部文件夹。

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::fs::{self, File};
use std::io::{BufRead, BufReader, Cursor, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::time::Duration;

const OVERLAY_MAGIC: &[u8; 8] = b"EMCBNDL1";
const OVERLAY_FOOTER_LEN: u64 = 16;
const BACKEND_ARCHIVE_NAME: &str = "backend-bundle.zip";
const BACKEND_EXE_NAME: &str = "emc-backend.exe";
const READY_MARKER: &str = ".ready";

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "snake_case")]
pub struct StatusSnapshot {
    pub state: String,
    pub message: String,
    pub detail: Option<String>,
}

#[derive(Debug, Clone)]
pub enum BackendState {
    Preparing(String),
    Starting(String),
    Ready { port: u16, token: String },
    Failed(String),
}

impl BackendState {
    pub fn snapshot(&self) -> StatusSnapshot {
        match self {
            BackendState::Preparing(msg) => StatusSnapshot {
                state: "preparing".into(),
                message: msg.clone(),
                detail: None,
            },
            BackendState::Starting(msg) => StatusSnapshot {
                state: "starting".into(),
                message: msg.clone(),
                detail: None,
            },
            BackendState::Ready { .. } => StatusSnapshot {
                state: "ready".into(),
                message: "后台服务已就绪".into(),
                detail: None,
            },
            BackendState::Failed(err) => StatusSnapshot {
                state: "failed".into(),
                message: "后台服务启动失败".into(),
                detail: Some(err.clone()),
            },
        }
    }
}

#[derive(Debug, Deserialize)]
struct Handshake {
    ready: bool,
    port: Option<u16>,
    token: Option<String>,
    message: Option<String>,
    error: Option<String>,
}

pub struct BackendManager {
    pub data_root: PathBuf,
    state: Mutex<BackendState>,
    child: Mutex<Option<Child>>,
    http: ureq::Agent,
}

impl BackendManager {
    pub fn new(data_root: PathBuf) -> Arc<Self> {
        let http = ureq::AgentBuilder::new()
            .timeout_connect(Duration::from_secs(3))
            .timeout_read(Duration::from_secs(120))
            .build();
        Arc::new(Self {
            data_root,
            state: Mutex::new(BackendState::Starting("正在准备启动…".into())),
            child: Mutex::new(None),
            http,
        })
    }

    pub fn set_state(&self, next: BackendState) {
        if let Ok(mut guard) = self.state.lock() {
            *guard = next;
        }
    }

    pub fn status(&self) -> StatusSnapshot {
        self.state
            .lock()
            .map(|g| g.snapshot())
            .unwrap_or(StatusSnapshot {
                state: "failed".into(),
                message: "状态锁不可用".into(),
                detail: None,
            })
    }

    pub fn is_ready(&self) -> bool {
        matches!(self.state.lock().ok().as_deref(), Some(BackendState::Ready { .. }))
    }

    /// 异步启动后台流程（避免阻塞主窗口首帧渲染）。
    pub fn spawn_start(self: &Arc<Self>) {
        let mgr = Arc::clone(self);
        std::thread::spawn(move || {
            if let Err(err) = mgr.start_blocking() {
                mgr.set_state(BackendState::Failed(err));
            }
        });
    }

    fn start_blocking(&self) -> Result<(), String> {
        let mut cmd = self.resolve_backend_command()?;
        cmd.env("EMC_DATA_ROOT", &self.data_root)
            .env("EMC_MANAGED_BRIDGE", "1")
            .env("PYTHONIOENCODING", "utf-8")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());

        self.set_state(BackendState::Starting("正在启动后台服务…".into()));

        #[cfg(target_os = "windows")]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x0800_0000;
            cmd.creation_flags(CREATE_NO_WINDOW);
        }

        let mut child = cmd
            .spawn()
            .map_err(|e| format!("无法启动 Python 后台进程: {e}"))?;

        let stdout = child
            .stdout
            .take()
            .ok_or_else(|| "无法读取后台进程握手输出".to_string())?;
        let mut reader = BufReader::new(stdout);
        let mut line = String::new();
        reader
            .read_line(&mut line)
            .map_err(|e| format!("读取后台握手信息失败: {e}"))?;

        if line.trim().is_empty() {
            let mut err_buf = String::new();
            if let Some(stderr) = child.stderr.take() {
                let mut err_reader = BufReader::new(stderr);
                let _ = err_reader.read_to_string(&mut err_buf);
            }
            let _ = child.kill();
            let detail = err_buf.trim();
            return Err(if detail.is_empty() {
                "后台进程提前退出，未返回握手信息".into()
            } else {
                format!("后台进程提前退出: {detail}")
            });
        }

        let handshake: Handshake = serde_json::from_str(line.trim())
            .map_err(|e| format!("解析后台握手信息失败: {e}（原文: {}）", line.trim()))?;

        if !handshake.ready {
            let msg = handshake
                .message
                .or(handshake.error)
                .unwrap_or_else(|| "后台拒绝启动".into());
            let _ = child.kill();
            return Err(msg);
        }

        let port = handshake.port.ok_or_else(|| "握手缺少 port".to_string())?;
        let token = handshake.token.ok_or_else(|| "握手缺少 token".to_string())?;

        let health_url = format!("http://127.0.0.1:{port}/health");
        self.http
            .get(&health_url)
            .call()
            .map_err(|e| format!("后台健康检查失败: {e}"))?;

        if let Ok(mut guard) = self.child.lock() {
            *guard = Some(child);
        }
        self.set_state(BackendState::Ready { port, token });
        Ok(())
    }

    /// 定位后台命令优先级：
    /// 1. 当前 exe 尾部内嵌的 `EMCBNDL1` 后端包（单 exe 正式形态，首次释放复用）；
    /// 2. 同级 `backend-bundle.zip`（备用形态）；
    /// 3. 同级 `backend/emc-backend.exe`（本地调试目录形态）；
    /// 4. 开发态仓库 `.venv\Scripts\python.exe` 或系统 `python`。
    fn resolve_backend_command(&self) -> Result<Command, String> {
        if let Ok(current_exe) = std::env::current_exe() {
            if let Some(backend_exe) = self.ensure_embedded_overlay_backend(&current_exe)? {
                let mut cmd = Command::new(backend_exe);
                cmd.arg("--bridge");
                return Ok(cmd);
            }

            if let Some(dir) = current_exe.parent() {
                let archive = dir.join(BACKEND_ARCHIVE_NAME);
                if archive.is_file() {
                    let backend_exe = self.ensure_cached_backend_file(&archive)?;
                    let mut cmd = Command::new(backend_exe);
                    cmd.arg("--bridge");
                    return Ok(cmd);
                }
                let direct_exe = dir.join("backend").join(BACKEND_EXE_NAME);
                if direct_exe.is_file() {
                    let mut cmd = Command::new(direct_exe);
                    cmd.arg("--bridge");
                    return Ok(cmd);
                }
            }
        }

        let venv_python = self.data_root.join(".venv").join("Scripts").join("python.exe");
        let python = if venv_python.is_file() {
            venv_python
        } else {
            PathBuf::from("python")
        };
        let mut cmd = Command::new(python);
        cmd.current_dir(&self.data_root)
            .args(["-m", "endfieldmodcontroller.app", "--bridge"]);
        Ok(cmd)
    }

    fn read_overlay_range(exe_path: &Path) -> Result<Option<(u64, u64)>, String> {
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

    /// 检测并释放当前 exe 尾部的内嵌后端包。
    fn ensure_embedded_overlay_backend(&self, exe_path: &Path) -> Result<Option<PathBuf>, String> {
        let Some((zip_offset, zip_len)) = Self::read_overlay_range(exe_path)? else {
            return Ok(None);
        };
        let exe_stem = exe_path
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("emc")
            .to_lowercase();
        let edition_tag = if exe_stem.contains("lite") { "lite" } else { "full" };

        let mut file = File::open(exe_path).map_err(|e| format!("无法打开主程序: {e}"))?;
        file.seek(SeekFrom::Start(zip_offset))
            .map_err(|e| format!("定位内嵌包数据失败: {e}"))?;
        let mut zip_bytes = Vec::with_capacity(zip_len as usize);
        file.take(zip_len)
            .read_to_end(&mut zip_bytes)
            .map_err(|e| format!("读取内嵌包数据失败: {e}"))?;

        let fingerprint = simple_fnv1a64(&zip_bytes);
        let tag = format!("{edition_tag}-v{}-{fingerprint:016x}", env!("CARGO_PKG_VERSION"));
        let backend_exe = self.extract_zip_reader(Cursor::new(zip_bytes), &tag)?;
        Ok(Some(backend_exe))
    }

    /// 备用路径：从同级 `backend-bundle.zip` 解压到缓存目录。
    fn ensure_cached_backend_file(&self, archive_path: &Path) -> Result<PathBuf, String> {
        let size = fs::metadata(archive_path).map(|m| m.len()).unwrap_or(0);
        let tag = format!("ext-v{}-{size}", env!("CARGO_PKG_VERSION"));
        let cache_exe = Self::cache_root()?.join(&tag).join(BACKEND_EXE_NAME);
        let marker = Self::cache_root()?.join(&tag).join(READY_MARKER);
        if marker.is_file() && cache_exe.is_file() {
            return Ok(cache_exe);
        }
        let file = File::open(archive_path).map_err(|e| format!("无法打开后端包: {e}"))?;
        self.extract_zip_reader(file, &tag)
    }

    fn cache_root() -> Result<PathBuf, String> {
        let local_app_data = std::env::var_os("LOCALAPPDATA")
            .map(PathBuf::from)
            .ok_or_else(|| "无法定位系统 LOCALAPPDATA 目录".to_string())?;
        Ok(local_app_data.join("EndfieldModController").join("backend"))
    }

    fn find_ready_backend(cache_root: &Path, tag: &str) -> Option<PathBuf> {
        let target_dir = cache_root.join(tag);
        let marker = target_dir.join(READY_MARKER);
        let backend_exe = target_dir.join(BACKEND_EXE_NAME);
        if marker.is_file() && backend_exe.is_file() {
            return Some(backend_exe);
        }
        // 兜底复用上一次因杀软占用未能 rename 的完整目录（必须同时具备 .ready 和 emc-backend.exe）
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

    fn extract_zip_reader<R: Read + Seek>(&self, reader: R, tag: &str) -> Result<PathBuf, String> {
        let cache_root = Self::cache_root()?;
        self.extract_zip_into(&cache_root, reader, tag)
    }

    fn extract_zip_into<R: Read + Seek>(
        &self,
        cache_root: &Path,
        reader: R,
        tag: &str,
    ) -> Result<PathBuf, String> {
        if let Some(existing) = Self::find_ready_backend(cache_root, tag) {
            return Ok(existing);
        }

        let target_dir = cache_root.join(tag);
        self.set_state(BackendState::Preparing(
            "正在准备运行环境（仅首次需要）…".into(),
        ));

        fs::create_dir_all(cache_root).map_err(|e| format!("无法创建缓存目录: {e}"))?;
        let staging_dir = cache_root.join(format!("{tag}.tmp-{}", std::process::id()));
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
            if entry.name().ends_with('/') {
                fs::create_dir_all(&out_path).map_err(|e| format!("创建目录失败: {e}"))?;
            } else {
                if let Some(parent) = out_path.parent() {
                    fs::create_dir_all(parent).map_err(|e| format!("创建父目录失败: {e}"))?;
                }
                let mut outfile =
                    File::create(&out_path).map_err(|e| format!("写入文件失败: {e}"))?;
                std::io::copy(&mut entry, &mut outfile)
                    .map_err(|e| format!("解压文件失败: {e}"))?;
                let _ = outfile.flush();
                drop(outfile);
            }
        }

        let staging_exe = staging_dir.join(BACKEND_EXE_NAME);
        if !staging_exe.is_file() {
            let _ = fs::remove_dir_all(&staging_dir);
            return Err(format!("后端包缺少 {BACKEND_EXE_NAME}"));
        }

        let mut ready_file =
            File::create(staging_dir.join(READY_MARKER)).map_err(|e| format!("写入就绪标记失败: {e}"))?;
        let _ = writeln!(ready_file, "ok");
        let _ = ready_file.flush();
        drop(ready_file);

        // Windows Defender 会短时扫描刚写完的 exe/dll，导致 rename 偶发 os error 5。
        // 这里做退避重试；若仍被目录级占用，直接复用已校验完整的 staging_dir，绝不启动失败。
        let mut last_err = None;
        for attempt in 0..10 {
            if let Some(existing) = Self::find_ready_backend(cache_root, tag) {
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

        // 兜底：staging_dir 本身已解压完整并写入 .ready，直接从它启动，下次 find_ready_backend 也能直接命中。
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

    /// 转发一次 API 调用到 Python Bridge。
    pub fn invoke(&self, method: &str, args: Vec<Value>) -> Result<Value, String> {
        let (port, token) = match self.state.lock().ok().as_deref() {
            Some(BackendState::Ready { port, token }) => (*port, token.clone()),
            Some(BackendState::Failed(err)) => return Err(err.clone()),
            _ => return Err("后台服务尚未就绪".into()),
        };

        let url = format!("http://127.0.0.1:{port}/invoke");
        let resp = self
            .http
            .post(&url)
            .set("Authorization", &format!("Bearer {token}"))
            .send_json(json!({ "method": method, "args": args }));

        match resp {
            Ok(ok_resp) => {
                let body: Value = ok_resp
                    .into_json()
                    .map_err(|e| format!("解析后台返回失败: {e}"))?;
                if body.get("ok").and_then(Value::as_bool) == Some(true) {
                    Ok(body.get("result").cloned().unwrap_or(Value::Null))
                } else {
                    Err(body
                        .get("error")
                        .and_then(Value::as_str)
                        .unwrap_or("后台调用失败")
                        .to_string())
                }
            }
            Err(ureq::Error::Status(_, err_resp)) => {
                let body: Value = err_resp.into_json().unwrap_or(Value::Null);
                Err(body
                    .get("error")
                    .and_then(Value::as_str)
                    .unwrap_or("后台返回错误")
                    .to_string())
            }
            Err(err) => Err(format!("通信失败: {err}")),
        }
    }

    /// 优雅退出：通知 `/shutdown`、关闭 stdin 管道，超时后强制结束。
    pub fn shutdown(&self) {
        if let Some((port, token)) = self.state.lock().ok().and_then(|g| match &*g {
            BackendState::Ready { port, token } => Some((*port, token.clone())),
            _ => None,
        }) {
            let url = format!("http://127.0.0.1:{port}/shutdown");
            let _ = self
                .http
                .post(&url)
                .set("Authorization", &format!("Bearer {token}"))
                .timeout(Duration::from_millis(800))
                .call();
        }

        if let Ok(mut guard) = self.child.lock() {
            if let Some(mut child) = guard.take() {
                drop(child.stdin.take());
                let deadline = std::time::Instant::now() + Duration::from_millis(1200);
                while std::time::Instant::now() < deadline {
                    if let Ok(Some(_)) = child.try_wait() {
                        return;
                    }
                    std::thread::sleep(Duration::from_millis(50));
                }
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}

fn simple_fnv1a64(bytes: &[u8]) -> u64 {
    let mut hash: u64 = 0xcbf29ce484222325;
    for b in bytes {
        hash ^= *b as u64;
        hash = hash.wrapping_mul(0x100000001b3);
    }
    hash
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
        let mgr = BackendManager::new(tmp.clone());
        let data = make_test_zip();

        let first = mgr
            .extract_zip_into(&tmp, Cursor::new(data.clone()), "lite-test")
            .expect("first extract should succeed");
        assert!(first.is_file());
        assert!(first.parent().unwrap().join(READY_MARKER).is_file());

        // 第二次应直接命中缓存复用
        let second = mgr
            .extract_zip_into(&tmp, Cursor::new(data), "lite-test")
            .expect("second reuse should succeed");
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

        let found = BackendManager::find_ready_backend(&tmp, "lite-v2");
        assert_eq!(found, Some(fallback_dir.join(BACKEND_EXE_NAME)));

        let _ = fs::remove_dir_all(&tmp);
    }
}
