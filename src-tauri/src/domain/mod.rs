// SPDX-License-Identifier: AGPL-3.0-only
//! 领域层（纯判断）：不直接依赖文件系统、进程、注册表、网络或窗口句柄。

pub mod boot;
pub mod device;
pub mod filewatch;
pub mod hot_reload;
pub mod paths;
pub mod ports;
