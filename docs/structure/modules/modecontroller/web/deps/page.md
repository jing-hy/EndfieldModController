---
uid: c09a8212
id: modecontroller.web.deps.page
parent: modecontroller.web.deps
tags: [frontend]
name: {zh: "依赖页装配", en: "Dependency page"}
description:
  zh: >
      只装配操作条 / 摘要三格 / 组件状态卡。
      
  en: >
      Assembles toolbar, tiles, card.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.624Z"
fingerprint: 9649b379a9db437881740522d3730b4e3174aeba79551218bbf8ff6d9b833fbc
source:
  - path: "frontend/src/pages/DepsPage.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.deps.cards
    label: {zh: "装配三块组件", en: "Assembles three components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-deps
    label: {zh: "取得状态与动作", en: "Gets state and actions"}
---
