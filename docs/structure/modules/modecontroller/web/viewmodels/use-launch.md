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
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T07:51:43.401Z"
fingerprint: 836497557abd98fdf3c3c6066ac8cca11f73c23c856f74165056c01439fcfacf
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
