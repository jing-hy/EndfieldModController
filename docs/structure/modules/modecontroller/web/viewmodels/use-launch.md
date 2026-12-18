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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.758Z"
fingerprint: 5d82a6b71d9f7412170a82eb31fc47ad82b13c6823b555570c312e4e70230e67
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
