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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.031Z"
fingerprint: 8d091365ac73b7be52ad7892911e16d0cbbe2b6e93784ebdb9c3ef8b586f8792
source:
  - path: "frontend/src/viewmodels/useLaunch.ts"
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
