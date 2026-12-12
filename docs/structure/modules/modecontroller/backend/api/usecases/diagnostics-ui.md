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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.484Z"
fingerprint: cf3d5e82501285aa30536f86cde5672d71bf8b9f89440630a5b2242efd2503c4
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
