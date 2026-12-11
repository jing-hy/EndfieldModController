---
uid: 0ae284f1
id: modecontroller.backend.diag.usecases.logs
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "日志清理", en: "Log Retention"}
description:
  zh: >
      读尾、清空、按保留天数自动清理。
      
  en: >
      读尾、清空、按保留天数自动清理。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.489Z"
fingerprint: 87ec4fb22cbb2e8dd85920d2261cf0b446264a3d6772cab9c53369ed0ebb0277
source:
  - path: "endfieldmodcontroller/usecases/diag/logs.py"
    line: 1
    end_line: 65
apis:
  - protocol: rpc
    path: "read_diagnostic_log"
    description:
      zh: >
          对外接口 read_diagnostic_log
          
      en: >
          Public entry read_diagnostic_log
          
  - protocol: rpc
    path: "clear_logs"
    description:
      zh: >
          对外接口 clear_logs
          
      en: >
          Public entry clear_logs
          
  - protocol: rpc
    path: "auto_clear_logs"
    description:
      zh: >
          对外接口 auto_clear_logs
          
      en: >
          Public entry auto_clear_logs
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
