---
uid: de1a2143
id: modecontroller.backend.diag.iface.paths
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "诊断路径", en: "Diagnostic Paths"}
description:
  zh: >
      runtime/logs/会话/每日/启动/冲突台账路径与系统目录。
      
  en: >
      runtime/logs/会话/每日/启动/冲突台账路径与系统目录。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.334Z"
fingerprint: 1039b53bcd5a55d42a87bbe0bd4007bd1dcb53991898286fe8edbf1f64248f45
source:
  - path: "endfieldmodcontroller/diag/paths.py"
    line: 1
    end_line: 95
apis:
  - protocol: rpc
    path: "diag.paths.logs_dir"
    description:
      zh: >
          对外接口 logs_dir
          
      en: >
          Public entry logs_dir
          
  - protocol: rpc
    path: "diag.paths.session_log_path"
    description:
      zh: >
          对外接口 session_log_path
          
      en: >
          Public entry session_log_path
          
  - protocol: rpc
    path: "diag.paths.daily_log_path"
    description:
      zh: >
          对外接口 daily_log_path
          
      en: >
          Public entry daily_log_path
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
