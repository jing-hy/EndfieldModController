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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.030Z"
fingerprint: 51aad859fb1b83f7c4227c8a453e8931534783d701d7b7f75be1eb5bd8f53010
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
