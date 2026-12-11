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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:28.528Z"
fingerprint: 443922cc62b5f7f013949e221c644e4432e934b186773ee71d25da7b06cdde5e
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
