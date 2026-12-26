// SPDX-License-Identifier: AGPL-3.0-only
//! 接口适配层（动手侧）：封装 Windows 原生能力（单实例锁、作业对象、系统文件对话框）。

pub mod dialog;
pub mod job;
pub mod single_instance;
