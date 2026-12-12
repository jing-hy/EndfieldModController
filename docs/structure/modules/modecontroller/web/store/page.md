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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.022Z"
fingerprint: 64861590ec855afd0d98f655529151b34bc183fa0227b8cf9e4b494257b33074
source:
  - path: "frontend/src/pages/StorePage.vue"
apis:
  - protocol: file
    path: "StorePage"
    description:
      zh: >
          纯数据/配置：商城页装配；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Store page); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.store.cards
    label: {zh: "装配五个组件", en: "Assembles five components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-store
    label: {zh: "取得这一屏的状态与动作", en: "Gets view state and actions"}
---
