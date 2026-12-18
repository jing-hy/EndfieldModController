---
uid: 08a3cef9
id: modecontroller.backend.diag.iface.procs
parent: modecontroller.backend.diag.iface
tags: [diagnostics]
name: {zh: "进程事实", en: "Process Facts"}
description:
  zh: >
      PID 枚举、命令行、句柄存活与退出码、模块枚举（Win32）。
      
  en: >
      PID 枚举、命令行、句柄存活与退出码、模块枚举（Win32）。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.688Z"
fingerprint: 14590a9d7ad43ba8f00eb3c9992fd6cf90dbbd3d36a803c155ad14197f64d11f
source:
  - path: "endfieldmodcontroller/diag/procs.py"
    line: 1
    end_line: 178
apis:
  - protocol: rpc
    path: "tasklist_rows"
    description:
      zh: >
          对外接口 tasklist_rows
          
      en: >
          Public entry tasklist_rows
          
  - protocol: rpc
    path: "process_ids"
    description:
      zh: >
          对外接口 process_ids
          
      en: >
          Public entry process_ids
          
  - protocol: rpc
    path: "command_line"
    description:
      zh: >
          对外接口 command_line
          
      en: >
          Public entry command_line
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
