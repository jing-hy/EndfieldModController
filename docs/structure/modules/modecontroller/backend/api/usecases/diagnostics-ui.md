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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.304Z"
fingerprint: ea643518282201e83c03a62429cecea1558f9f0554e4272f11da048108bce271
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
