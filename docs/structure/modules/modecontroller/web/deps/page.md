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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:36.700Z"
fingerprint: d3603cd4b233a70b438dbe351eb6253925e8bbb693577b77ade3859ef64e0636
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
