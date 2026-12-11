---
uid: 77ae3994
id: modecontroller.web.store.page
parent: modecontroller.web.store
tags: [frontend]
name: {zh: "商城页装配", en: "Store page"}
description:
  zh: >
      只装配工具栏 / 分类栏 / 卡片网格 / 详情 / 灯箱。
      
  en: >
      Assembles toolbar, rail, grid, detail, lightbox.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.101Z"
fingerprint: 7322a8cc1b9466edc4973f39147f768cc7f89ec9c0929b8f89eb0a6ace55ab7b
source:
  - path: "frontend/src/pages/StorePage.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.store.cards
    label: {zh: "装配五个组件", en: "Assembles five components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-store
    label: {zh: "取得这一屏的状态与动作", en: "Gets view state and actions"}
---
