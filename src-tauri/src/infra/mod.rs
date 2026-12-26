// SPDX-License-Identifier: AGPL-3.0-only
//! 接口适配层（动手侧）：封装 Windows 原生能力与 IO 实现。

pub mod bundle;
pub mod device_win;
pub mod dialog;
pub mod fs_primitives;
pub mod hotkey;
pub mod http_bridge;
pub mod job;
pub mod process;
pub mod single_instance;
pub mod window_input;
pub mod winlocks;
