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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.496Z"
fingerprint: a8081b28b9f39543c809fd8b1f19c573e9d44a0ea407b0ccb4854820118d27b7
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
