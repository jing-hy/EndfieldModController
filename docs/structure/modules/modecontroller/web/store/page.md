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
      
revision: ba25faff386a2e782de9a5920aaef53c9a298a53
updated_at: "2026-12-12T05:02:37.632Z"
fingerprint: fe0c94adb2209154628546f2806a38b7ad2ff5ca74d90aad7b6872a366d4d65e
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
