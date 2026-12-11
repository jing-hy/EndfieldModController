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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.419Z"
fingerprint: be7e1bb227e85902ccb2eb1122302422fcf2d72730bc2e752363d871f00b884e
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
