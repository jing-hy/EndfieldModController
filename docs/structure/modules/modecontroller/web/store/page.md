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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:19.759Z"
fingerprint: ab5a5d3f9a87923d52843b8cc36a78fa65bcaed99acef36874b2d1f4f4e1a9fa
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
