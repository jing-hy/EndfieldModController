---
uid: 117dd581
id: modecontroller.web.downloads.cards.task-progress
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "任务进度卡", en: "Task progress card"}
description:
  zh: >
      立绘与官方修复共用的进度块。
      
  en: >
      Shared progress block.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:53.071Z"
fingerprint: 5e39e6a9998b7def8a5859987f227b9bc950e66ce6c5b85a0166b73bf1cce094
source:
  - path: "frontend/src/components/downloads/TaskProgressCard.vue"
apis:
  - protocol: rpc
    path: "downloads.TaskProgressCard.title"
    description:
      zh: >
          组件入参 title。
      en: >
          Component prop title.
  - protocol: rpc
    path: "downloads.TaskProgressCard.type"
    description:
      zh: >
          组件入参 type。
      en: >
          Component prop type.
  - protocol: rpc
    path: "downloads.TaskProgressCard.default"
    description:
      zh: >
          组件入参 default。
      en: >
          Component prop default.
  - protocol: rpc
    path: "downloads.TaskProgressCard.badge"
    description:
      zh: >
          组件入参 badge。
      en: >
          Component prop badge.
deps:
  - kind: event
    to: modecontroller.web.downloads.page
    label: {zh: "由页面传属性", en: "Driven by the page"}
---
