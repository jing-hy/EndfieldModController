---
uid: 6ffadff7
id: modecontroller.web.viewmodels.use-launch
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "启动流程编排", en: "Launch flow"}
description:
  zh: >
      门禁→组件→版本表→VC++→launch→跟日志→看结果；轮询、弹窗、跳页。
      
  en: >
      Launch sequence, polling, dialogs.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 8604d0cd73ae211d9acd8125f7d83a4b2ac6eba3b77383aa9338ce15e078f96e
source:
  - path: "frontend/src/viewmodels/useLaunch.ts"
    line: 1
    end_line: 788
apis:
  - protocol: rpc
    path: "viewmodels.useLaunch.useLaunch"
    description:
      zh: >
          useLaunch 的对外入口。
          
      en: >
          Public entry useLaunch of Launch flow.
          
deps:
  - kind: call
    to: modecontroller.web.domain.launch
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
