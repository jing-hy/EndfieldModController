---
uid: 8e1f7511
id: modecontroller.backend.api.usecases.diagnostics-ui
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "诊断界面", en: "Diagnostics UI"}
description:
  zh: >
      日志尾部、导出、修复请求、更新进度的界面侧编排。
      
  en: >
      日志尾部、导出、修复请求、更新进度的界面侧编排。
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.861Z"
fingerprint: 78a3559417e8f6d6816d9a78a902e58798fc758d9f178ecb05d6220989db2554
source:
  - path: "endfieldmodcontroller/usecases/session/diagnostics_ui.py"
    line: 1
    end_line: 503
apis:
  - protocol: rpc
    path: "session.diagnostics_ui.tail_count"
    description:
      zh: >
          对外接口 tail_count
          
      en: >
          Public entry tail_count
          
  - protocol: rpc
    path: "session.diagnostics_ui.log_sources"
    description:
      zh: >
          对外接口 log_sources
          
      en: >
          Public entry log_sources
          
  - protocol: rpc
    path: "session.diagnostics_ui.log_timeline"
    description:
      zh: >
          对外接口 log_timeline
          
      en: >
          Public entry log_timeline
          
---
