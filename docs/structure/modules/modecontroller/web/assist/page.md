---
uid: 1742146a
id: modecontroller.web.assist.page
parent: modecontroller.web.assist
tags: [frontend]
name: {zh: "辅助页装配", en: "Assist page assembly"}
description:
  zh: >
      只装配操作条 / 唯一卡（加载-空-分组）/ ⋯ 菜单浮层。
      
  en: >
      Assembles toolbar, card, menu.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.620Z"
fingerprint: fdb1bdcd162b1d4ca9304dab5097c9d3ca3b1795584da84e083667d53c81d789
source:
  - path: "frontend/src/pages/AssistPage.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.assist.cards
    label: {zh: "装配三块组件", en: "Assembles three components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-assist
    label: {zh: "取得状态与动作", en: "Gets state and actions"}
---
