// SPDX-License-Identifier: AGPL-3.0-only
//! Windows Restart Manager（`rstrtmgr.dll`）最小封装：反查文件持锁进程。

use serde::Serialize;
use std::collections::BTreeMap;
use std::path::Path;

#[derive(Debug, Clone, Serialize)]
pub struct LockHolder {
    pub pid: u32,
    pub name: String,
    pub app: String,
}

#[cfg(target_os = "windows")]
mod win {
    use super::LockHolder;
    use std::ffi::OsStr;
    use std::os::windows::ffi::OsStrExt;
    use std::path::Path;

    const CCH_RM_MAX_APP_NAME: usize = 255;
    const CCH_RM_MAX_SVC_NAME: usize = 63;
    const ERROR_MORE_DATA: u32 = 234;

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct FileTime {
        dw_low_date_time: u32,
        dw_high_date_time: u32,
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct RmUniqueProcess {
        dw_process_id: u32,
        process_start_time: FileTime,
    }

    #[repr(C)]
    #[derive(Clone, Copy)]
    struct RmProcessInfo {
        process: RmUniqueProcess,
        str_app_name: [u16; CCH_RM_MAX_APP_NAME + 1],
        str_service_short_name: [u16; CCH_RM_MAX_SVC_NAME + 1],
        application_type: u32,
        app_status: u32,
        ts_session_id: u32,
        b_restartable: i32,
    }

    #[link(name = "rstrtmgr")]
    extern "system" {
        fn RmStartSession(p_session_handle: *mut u32, dw_session_flags: u32, str_session_key: *mut u16) -> u32;
        fn RmRegisterResources(
            dw_session_handle: u32,
            n_files: u32,
            rgs_file_names: *const *const u16,
            n_applications: u32,
            rg_applications: *const core::ffi::c_void,
            n_services: u32,
            rgs_service_names: *const *const u16,
        ) -> u32;
        fn RmGetList(
            dw_session_handle: u32,
            pn_proc_info_needed: *mut u32,
            pn_proc_info: *mut u32,
            rg_affected_apps: *mut RmProcessInfo,
            lpdw_reboot_reasons: *mut u32,
        ) -> u32;
        fn RmEndSession(dw_session_handle: u32) -> u32;
    }

    fn to_wide_null(s: &OsStr) -> Vec<u16> {
        s.encode_wide().chain(std::iter::once(0)).collect()
    }

    pub fn holders_of_one(path: &Path) -> Vec<LockHolder> {
        let mut handle: u32 = 0;
        let mut key = [0u16; 256];
        for (i, ch) in "endfieldmodcontroller".encode_utf16().enumerate() {
            key[i] = ch;
        }
        unsafe {
            if RmStartSession(&mut handle, 0, key.as_mut_ptr()) != 0 {
                return Vec::new();
            }
            let wide_path = to_wide_null(path.as_os_str());
            let ptrs = [wide_path.as_ptr()];
            let mut rows = Vec::new();
            if RmRegisterResources(handle, 1, ptrs.as_ptr(), 0, std::ptr::null(), 0, std::ptr::null()) == 0 {
                let mut needed: u32 = 0;
                let mut count: u32 = 0;
                let mut reasons: u32 = 0;
                if RmGetList(handle, &mut needed, &mut count, std::ptr::null_mut(), &mut reasons) == ERROR_MORE_DATA
                    && needed > 0
                {
                    let mut infos: Vec<RmProcessInfo> = vec![std::mem::zeroed(); needed as usize];
                    count = needed;
                    if RmGetList(handle, &mut needed, &mut count, infos.as_mut_ptr(), &mut reasons) == 0 {
                        for info in infos.iter().take(count as usize) {
                            let end = info
                                .str_app_name
                                .iter()
                                .position(|&c| c == 0)
                                .unwrap_or(info.str_app_name.len());
                            let app = String::from_utf16_lossy(&info.str_app_name[..end]).trim().to_string();
                            let name = Path::new(&app)
                                .file_name()
                                .map(|s| s.to_string_lossy().to_string())
                                .unwrap_or_default();
                            rows.push(LockHolder {
                                pid: info.process.dw_process_id,
                                name,
                                app,
                            });
                        }
                    }
                }
            }
            let _ = RmEndSession(handle);
            rows
        }
    }
}

/// 返回 `{文件绝对路径: [LockHolder]}`，只包含确实被锁定的文件。
pub fn lock_holders(paths: &[impl AsRef<Path>]) -> BTreeMap<String, Vec<LockHolder>> {
    let mut found = BTreeMap::new();
    #[cfg(target_os = "windows")]
    for raw in paths {
        let p = raw.as_ref();
        if !p.is_file() {
            continue;
        }
        let resolved = std::fs::canonicalize(p).unwrap_or_else(|_| p.to_path_buf());
        let rows = win::holders_of_one(&resolved);
        if !rows.is_empty() {
            found.insert(resolved.to_string_lossy().to_string(), rows);
        }
    }
    #[cfg(not(target_os = "windows"))]
    let _ = paths;
    found
}
