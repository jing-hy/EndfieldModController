---
uid: aefdcddf
id: modecontroller.backend.diag.usecases.events
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "事件与阶段", en: "Events and Phases"}
description:
  zh: >
      事件日志、异常、系统信息、环境摘要、启动阶段。
      
  en: >
      事件日志、异常、系统信息、环境摘要、启动阶段。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.336Z"
fingerprint: 63e61f26522f82db80236ce32d43cf65a4f2bd716608ace6fe72917f2162f71d
source:
  - path: "endfieldmodcontroller/usecases/diag/events.py"
    line: 1
    end_line: 98
apis:
  - protocol: rpc
    path: "log_event"
    description:
      zh: >
          对外接口 log_event
          
      en: >
          Public entry log_event
          
  - protocol: rpc
    path: "log_exception"
    description:
      zh: >
          对外接口 log_exception
          
      en: >
          Public entry log_exception
          
  - protocol: rpc
    path: "log_ini_section"
    description:
      zh: >
          对外接口 log_ini_section
          
      en: >
          Public entry log_ini_section
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
