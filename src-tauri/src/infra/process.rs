// SPDX-License-Identifier: AGPL-3.0-only
//! 零子进程 Windows 进程快照枚举（`CreateToolhelp32Snapshot`）。

use crate::domain::ports::ProcessPort;
use std::collections::BTreeSet;

#[cfg(target_os = "windows")]
pub fn snapshot_pids(image_names: &[&str]) -> BTreeSet<u32> {
    const TH32CS_SNAPPROCESS: u32 = 0x0000_0002;
    const INVALID_HANDLE_VALUE: isize = -1;

    #[repr(C)]
    struct ProcessEntry32W {
        dw_size: u32,
        cnt_usage: u32,
        th32_process_id: u32,
        th32_default_heap_id: usize,
        th32_module_id: u32,
        cnt_threads: u32,
        th32_parent_process_id: u32,
        pc_pri_class_base: i32,
        dw_flags: u32,
        sz_exe_file: [u16; 260],
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn CreateToolhelp32Snapshot(dw_flags: u32, th32_process_id: u32) -> isize;
        fn Process32FirstW(h_snapshot: isize, lppe: *mut ProcessEntry32W) -> i32;
        fn Process32NextW(h_snapshot: isize, lppe: *mut ProcessEntry32W) -> i32;
        fn CloseHandle(h_object: isize) -> i32;
    }

    let wanted: BTreeSet<String> = image_names
        .iter()
        .map(|s| s.trim().to_ascii_lowercase())
        .filter(|s| !s.is_empty())
        .collect();
    if wanted.is_empty() {
        return BTreeSet::new();
    }

    let mut pids = BTreeSet::new();
    unsafe {
        let snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        if snap == 0 || snap == INVALID_HANDLE_VALUE {
            return pids;
        }
        let mut entry = std::mem::zeroed::<ProcessEntry32W>();
        entry.dw_size = std::mem::size_of::<ProcessEntry32W>() as u32;
        let mut ok = Process32FirstW(snap, &mut entry);
        while ok != 0 {
            let end = entry
                .sz_exe_file
                .iter()
                .position(|&c| c == 0)
                .unwrap_or(entry.sz_exe_file.len());
            let name = String::from_utf16_lossy(&entry.sz_exe_file[..end]).to_ascii_lowercase();
            if wanted.contains(&name) {
                pids.insert(entry.th32_process_id);
            }
            ok = Process32NextW(snap, &mut entry);
        }
        let _ = CloseHandle(snap);
    }
    pids
}

#[cfg(not(target_os = "windows"))]
pub fn snapshot_pids(_image_names: &[&str]) -> BTreeSet<u32> {
    BTreeSet::new()
}

pub struct WinProcessAdapter;

impl ProcessPort for WinProcessAdapter {
    fn image_pids(&self, image_names: &[&str]) -> BTreeSet<u32> {
        snapshot_pids(image_names)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn snapshot_finds_current_process() {
        #[cfg(target_os = "windows")]
        {
            let exe = std::env::current_exe().unwrap();
            let name = exe.file_name().unwrap().to_str().unwrap();
            let pids = snapshot_pids(&[name]);
            assert!(
                pids.contains(&std::process::id()),
                "expected current pid {} in {:?}",
                std::process::id(),
                pids
            );
        }
    }
}
