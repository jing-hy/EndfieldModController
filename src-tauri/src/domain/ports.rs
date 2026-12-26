// SPDX-License-Identifier: AGPL-3.0-only
//! 领域层声明的最小端口契约（依赖倒置：由 `infra/` 实现，组合根注入 `usecases/`）。

use crate::domain::device::RawSystemInfo;
use crate::domain::hot_reload::GameWindowRow;
use std::collections::BTreeSet;
use std::path::Path;

/// 基础文件读写端口（供用例层读写状态文件与判定存在性）。
pub trait FilePort: Sync {
    fn is_file(&self, path: &Path) -> bool;
    fn read_text_tolerant(&self, path: &Path) -> Result<String, String>;
    fn write_text_atomic(&self, path: &Path, text: &str) -> Result<(), String>;
}

/// 进程快照枚举端口。
pub trait ProcessPort: Sync {
    /// 返回匹配任意给定映像名（大小写不敏感）的运行中 PID 集合。
    fn image_pids(&self, image_names: &[&str]) -> BTreeSet<u32>;
}

/// 设备与显卡原始信息探测端口。
pub trait SystemInfoPort: Sync {
    fn collect_raw(&self, refresh: bool) -> RawSystemInfo;
}

/// 游戏窗口定位与真实按键输入端口。
pub trait WindowInputPort: Sync {
    fn list_game_windows(&self, keywords: &[String], process_names: &[&str]) -> Vec<GameWindowRow>;
    fn try_foreground(&self, hwnd: isize, attempts: usize, gap_ms: u64) -> bool;
    fn is_foreground(&self, hwnd: isize) -> bool;
    fn send_key(&self, vk: u16, hold_ms: u64) -> Result<(), String>;
    fn sleep_ms(&self, ms: u64);
    #[allow(dead_code)] // 预留供热重载前后校验配置文件更新时间使用
    fn file_mtime_secs(&self, path: &Path) -> f64;
}
