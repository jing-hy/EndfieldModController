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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.442Z"
fingerprint: e4dcb338839ec636fbb12193069ff67b31a768d79a29c20b45f670d7d55dd2c7
source:
  - path: "frontend/src/viewmodels/useLaunch.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.launch
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
