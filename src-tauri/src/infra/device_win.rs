// SPDX-License-Identifier: AGPL-3.0-only
//! 零子进程设备与显卡探测（注册表直读 + `GlobalMemoryStatusEx` + `OnceLock` 缓存）。

use crate::domain::device::RawSystemInfo;
use crate::domain::ports::SystemInfoPort;
use std::sync::OnceLock;

static RAW_CACHE: OnceLock<RawSystemInfo> = OnceLock::new();

#[cfg(target_os = "windows")]
mod win {
    use crate::domain::device::{DisplayAdapter, RawSystemInfo};
    use std::ffi::OsStr;
    use std::os::windows::ffi::OsStrExt;

    const HKEY_LOCAL_MACHINE: isize = 0x8000_0002u32 as i32 as isize;
    const KEY_READ: u32 = 0x20019;
    const REG_SZ: u32 = 1;
    const REG_EXPAND_SZ: u32 = 2;
    const REG_BINARY: u32 = 3;
    const REG_DWORD: u32 = 4;
    const REG_QWORD: u32 = 11;

    const DISPLAY_CLASS: &str =
        r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}";
    const CPU_KEY: &str = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0";
    const WIN_KEY: &str = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion";

    #[repr(C)]
    struct MemoryStatusEx {
        dw_length: u32,
        dw_memory_load: u32,
        ull_total_phys: u64,
        ull_avail_phys: u64,
        ull_total_page_file: u64,
        ull_avail_page_file: u64,
        ull_total_virtual: u64,
        ull_avail_virtual: u64,
        ull_avail_extended_virtual: u64,
    }

    #[link(name = "advapi32")]
    extern "system" {
        fn RegOpenKeyExW(
            h_key: isize,
            lp_sub_key: *const u16,
            ul_options: u32,
            sam_desired: u32,
            phk_result: *mut isize,
        ) -> i32;
        fn RegQueryValueExW(
            h_key: isize,
            lp_value_name: *const u16,
            lp_reserved: *mut u32,
            lp_type: *mut u32,
            lp_data: *mut u8,
            lpcb_data: *mut u32,
        ) -> i32;
        fn RegCloseKey(h_key: isize) -> i32;
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn GlobalMemoryStatusEx(lp_buffer: *mut MemoryStatusEx) -> i32;
    }

    fn wide_null(s: &str) -> Vec<u16> {
        OsStr::new(s).encode_wide().chain(std::iter::once(0)).collect()
    }

    fn reg_query_raw(subkey: &str, value_name: &str) -> Option<(u32, Vec<u8>)> {
        let sk = wide_null(subkey);
        let vn = wide_null(value_name);
        unsafe {
            let mut hkey: isize = 0;
            if RegOpenKeyExW(HKEY_LOCAL_MACHINE, sk.as_ptr(), 0, KEY_READ, &mut hkey) != 0 {
                return None;
            }
            let mut vtype: u32 = 0;
            let mut size: u32 = 0;
            let rc = RegQueryValueExW(
                hkey,
                vn.as_ptr(),
                std::ptr::null_mut(),
                &mut vtype,
                std::ptr::null_mut(),
                &mut size,
            );
            if rc != 0 || size == 0 {
                let _ = RegCloseKey(hkey);
                return None;
            }
            let mut buf = vec![0u8; size as usize];
            let rc2 = RegQueryValueExW(
                hkey,
                vn.as_ptr(),
                std::ptr::null_mut(),
                &mut vtype,
                buf.as_mut_ptr(),
                &mut size,
            );
            let _ = RegCloseKey(hkey);
            if rc2 != 0 {
                return None;
            }
            buf.truncate(size as usize);
            Some((vtype, buf))
        }
    }

    fn reg_str(subkey: &str, name: &str) -> String {
        let Some((vtype, bytes)) = reg_query_raw(subkey, name) else {
            return String::new();
        };
        if vtype != REG_SZ && vtype != REG_EXPAND_SZ {
            return String::new();
        }
        let u16s: Vec<u16> = bytes
            .chunks_exact(2)
            .map(|c| u16::from_le_bytes([c[0], c[1]]))
            .collect();
        let end = u16s.iter().position(|&c| c == 0).unwrap_or(u16s.len());
        String::from_utf16_lossy(&u16s[..end]).trim().to_string()
    }

    fn reg_qword_mb(subkey: &str, name: &str) -> u64 {
        let Some((vtype, bytes)) = reg_query_raw(subkey, name) else {
            return 0;
        };
        let value: u64 = match vtype {
            REG_QWORD if bytes.len() >= 8 => u64::from_le_bytes(bytes[..8].try_into().unwrap()),
            REG_DWORD if bytes.len() >= 4 => u32::from_le_bytes(bytes[..4].try_into().unwrap()) as u64,
            REG_BINARY if !bytes.is_empty() => {
                let mut acc = 0u64;
                for (i, &b) in bytes.iter().take(8).enumerate() {
                    acc |= (b as u64) << (i * 8);
                }
                acc
            }
            _ => 0,
        };
        if value == 0 {
            0
        } else {
            ((value as f64) / 1_048_576.0).round() as u64
        }
    }

    fn total_memory_mb() -> u64 {
        unsafe {
            let mut st = std::mem::zeroed::<MemoryStatusEx>();
            st.dw_length = std::mem::size_of::<MemoryStatusEx>() as u32;
            if GlobalMemoryStatusEx(&mut st) == 0 {
                return 0;
            }
            ((st.ull_total_phys as f64) / 1_048_576.0).round() as u64
        }
    }

    fn adapters() -> Vec<DisplayAdapter> {
        let mut found = Vec::new();
        for index in 0..16 {
            let path = format!(r"{DISPLAY_CLASS}\{index:04}");
            let name = reg_str(&path, "DriverDesc");
            if name.is_empty() {
                continue;
            }
            let low = name.to_ascii_lowercase();
            if low.starts_with("microsoft basic")
                || low.starts_with("microsoft hyper-v")
                || low.starts_with("microsoft remote")
            {
                continue;
            }
            let mem = {
                let m = reg_qword_mb(&path, "HardwareInformation.qwMemorySize");
                if m > 0 {
                    m
                } else {
                    reg_qword_mb(&path, "HardwareInformation.MemorySize")
                }
            };
            let vendor = reg_str(&path, "ProviderName");
            found.push(DisplayAdapter {
                name,
                driver: reg_str(&path, "DriverVersion"),
                memory_mb: mem,
                vendor: if vendor.is_empty() { None } else { Some(vendor) },
            });
        }
        found
    }

    pub fn collect_raw_uncached() -> RawSystemInfo {
        RawSystemInfo {
            cpu: reg_str(CPU_KEY, "ProcessorNameString"),
            cpu_cores: std::thread::available_parallelism()
                .map(|n| n.get())
                .unwrap_or(0),
            memory_mb: total_memory_mb(),
            os_name: reg_str(WIN_KEY, "ProductName"),
            os_version: reg_str(WIN_KEY, "DisplayVersion"),
            os_build: reg_str(WIN_KEY, "CurrentBuild"),
            adapters: adapters(),
        }
    }
}

pub fn collect_raw(refresh: bool) -> RawSystemInfo {
    #[cfg(target_os = "windows")]
    {
        if refresh {
            return win::collect_raw_uncached();
        }
        RAW_CACHE.get_or_init(win::collect_raw_uncached).clone()
    }
    #[cfg(not(target_os = "windows"))]
    {
        let _ = refresh;
        RawSystemInfo::default()
    }
}

pub struct WinDeviceAdapter;

impl SystemInfoPort for WinDeviceAdapter {
    fn collect_raw(&self, refresh: bool) -> RawSystemInfo {
        collect_raw(refresh)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::Instant;

    #[test]
    fn collect_raw_cold_start_benchmark() {
        #[cfg(target_os = "windows")]
        {
            let t0 = Instant::now();
            let info = collect_raw(true);
            let elapsed_ms = t0.elapsed().as_secs_f64() * 1000.0;
            println!(
                "BENCH device_collect_raw_cold_ms={elapsed_ms:.3} cpu=\"{}\" mem_mb={} adapters={}",
                info.cpu,
                info.memory_mb,
                info.adapters.len()
            );
            assert!(info.memory_mb > 0);
        }
    }
}
