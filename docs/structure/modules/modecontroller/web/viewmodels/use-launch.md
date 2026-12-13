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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.041Z"
fingerprint: ed6f850e80117f85ad51056658380866ed18fda79056c6a6a754b79f15b31794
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
