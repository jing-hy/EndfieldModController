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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:26.120Z"
fingerprint: 568787cdd298522f5d3343bd69ae461c2ec1945692d667ca50350c44cee4bd28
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
