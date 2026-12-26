// SPDX-License-Identifier: AGPL-3.0-only
//! 瘦身后的受管 Python 后台生命周期编排器。
//!
//! 内嵌包解压/缓存清理已下沉至 `infra::bundle`，HTTP 通信已下沉至 `infra::http_bridge`。

use crate::domain::boot::{can_begin_start, LifecyclePhase};
use crate::infra::bundle::{self, BACKEND_ARCHIVE_NAME, BACKEND_EXE_NAME};
use crate::infra::http_bridge::HttpBridgeClient;
use crate::infra::job::ProcessJob;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::io::{BufRead, BufReader, Read};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "snake_case")]
pub struct StatusSnapshot {
    pub state: String,
    pub message: String,
    pub detail: Option<String>,
}

#[derive(Debug, Clone)]
pub enum BackendState {
    Idle,
    Preparing(String),
    Starting(String),
    Ready { port: u16, token: String },
    Failed(String),
}

impl BackendState {
    pub fn phase(&self) -> LifecyclePhase {
        match self {
            BackendState::Idle => LifecyclePhase::Idle,
            BackendState::Preparing(_) => LifecyclePhase::Preparing,
            BackendState::Starting(_) => LifecyclePhase::Starting,
            BackendState::Ready { .. } => LifecyclePhase::Ready,
            BackendState::Failed(_) => LifecyclePhase::Failed,
        }
    }

    pub fn snapshot(&self) -> StatusSnapshot {
        match self {
            BackendState::Idle => StatusSnapshot {
                state: "starting".into(),
                message: "正在启动后台服务…".into(),
                detail: None,
            },
            BackendState::Starting(msg) => StatusSnapshot {
                state: "starting".into(),
                message: msg.clone(),
                detail: None,
            },
            BackendState::Preparing(msg) => StatusSnapshot {
                state: "preparing".into(),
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
    job: Option<ProcessJob>,
    generation: AtomicU64,
    bridge: HttpBridgeClient,
}

impl BackendManager {
    pub fn new(data_root: PathBuf) -> Arc<Self> {
        Arc::new(Self {
            data_root,
            state: Mutex::new(BackendState::Idle),
            child: Mutex::new(None),
            job: ProcessJob::create(),
            generation: AtomicU64::new(0),
            bridge: HttpBridgeClient::new(),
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
        matches!(
            self.state.lock().ok().as_deref(),
            Some(BackendState::Ready { .. })
        )
    }

    /// 异步启动后台流程：原子检查状态守卫，防止并发重复拉起。
    pub fn spawn_start(self: &Arc<Self>) {
        let my_gen = {
            let Ok(mut guard) = self.state.lock() else {
                return;
            };
            if !can_begin_start(guard.phase()) {
                return;
            }
            *guard = BackendState::Starting("正在准备启动…".into());
            self.generation.fetch_add(1, Ordering::SeqCst) + 1
        };

        let mgr = Arc::clone(self);
        std::thread::Builder::new()
            .name(format!("emc-backend-boot-{my_gen}"))
            .spawn(move || {
                if let Err(err) = mgr.start_blocking(my_gen) {
                    if mgr.generation.load(Ordering::SeqCst) == my_gen {
                        mgr.set_state(BackendState::Failed(err));
                    }
                }
            })
            .ok();
    }

    fn start_blocking(&self, my_gen: u64) -> Result<(), String> {
        let mut cmd = self.resolve_backend_command()?;
        cmd.env("EMC_DATA_ROOT", &self.data_root)
            .env("EMC_MANAGED_BRIDGE", "1")
            .env("EMC_VERSION", env!("CARGO_PKG_VERSION"))
            .env("PYTHONIOENCODING", "utf-8")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());

        if let Ok(shell_exe) = std::env::current_exe() {
            cmd.env("EMC_SHELL_EXE", shell_exe);
        }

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

        if let Some(ref job) = self.job {
            let _ = job.assign(&child);
        }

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

        self.bridge.health_check(port)?;

        if self.generation.load(Ordering::SeqCst) != my_gen {
            let _ = child.kill();
            let _ = child.wait();
            return Ok(());
        }

        if let Ok(mut guard) = self.child.lock() {
            *guard = Some(child);
        }
        self.set_state(BackendState::Ready { port, token });
        Ok(())
    }

    fn resolve_backend_command(&self) -> Result<Command, String> {
        let on_preparing = || {
            self.set_state(BackendState::Preparing(
                "正在准备运行环境（仅首次需要）…".into(),
            ));
        };

        if let Ok(current_exe) = std::env::current_exe() {
            if let Some(backend_exe) =
                bundle::ensure_embedded_overlay_backend(&current_exe, on_preparing)?
            {
                let mut cmd = Command::new(backend_exe);
                cmd.arg("--bridge");
                return Ok(cmd);
            }

            if let Some(dir) = current_exe.parent() {
                let archive = dir.join(BACKEND_ARCHIVE_NAME);
                if archive.is_file() {
                    let backend_exe = bundle::ensure_cached_backend_file(&archive, on_preparing)?;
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

        let venv_python = self
            .data_root
            .join(".venv")
            .join("Scripts")
            .join("python.exe");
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

    fn invoke_inner(&self, method: &str, args: Vec<Value>, fast: bool) -> Result<Value, String> {
        let (port, token, call_gen) = {
            let gen = self.generation.load(Ordering::SeqCst);
            match self.state.lock().ok().as_deref() {
                Some(BackendState::Ready { port, token }) => (*port, token.clone(), gen),
                Some(BackendState::Failed(err)) => return Err(err.clone()),
                _ => return Err("后台服务尚未就绪".into()),
            }
        };

        let result = self.bridge.invoke(port, &token, method, args, fast);
        match result {
            Err(_) if self.generation.load(Ordering::SeqCst) != call_gen => {
                Err("后台服务已重启，请重试".into())
            }
            other => other,
        }
    }

    /// 转发一次 API 调用到 Python Bridge（默认 120s 读超时）。
    pub fn invoke(&self, method: &str, args: Vec<Value>) -> Result<Value, String> {
        self.invoke_inner(method, args, false)
    }

    /// 短超时转发（供覆盖层监督轮询等轻量状态检查使用）。
    pub fn invoke_fast(&self, method: &str, args: Vec<Value>) -> Result<Value, String> {
        self.invoke_inner(method, args, true)
    }

    /// 优雅退出：通知 `/shutdown`、关闭 stdin 管道，超时后强制结束。
    pub fn shutdown(&self) {
        if let Some((port, token)) = self.state.lock().ok().and_then(|g| match &*g {
            BackendState::Ready { port, token } => Some((*port, token.clone())),
            _ => None,
        }) {
            self.bridge.shutdown(port, &token);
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
