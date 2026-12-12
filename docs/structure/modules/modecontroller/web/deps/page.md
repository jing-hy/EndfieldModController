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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.983Z"
fingerprint: 2c2f7d37d3797024710e671340c6324c7002769b4ad847e9fdfcef7319687e39
source:
  - path: "frontend/src/pages/DepsPage.vue"
apis:
  - protocol: file
    path: "DepsPage"
    description:
      zh: >
          纯数据/配置：依赖页装配；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Dependency page); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.deps.cards
    label: {zh: "装配三块组件", en: "Assembles three components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-deps
    label: {zh: "取得状态与动作", en: "Gets state and actions"}
---
