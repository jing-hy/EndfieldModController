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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.084Z"
fingerprint: 9b23b34b34b9b5dc350ce9faf56299923c8cebdd2c31c12c5ed6008d56d9575b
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
