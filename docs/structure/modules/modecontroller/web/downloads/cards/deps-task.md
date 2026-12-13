---
uid: 4d849e81
id: modecontroller.web.downloads.cards.deps-task
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "依赖任务卡", en: "Dependency task card"}
description:
  zh: >
      组件补齐的进度与分级日志。
      
  en: >
      Component task progress and log.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.029Z"
fingerprint: 4408b0c7ba53858a30aea9b5f05ef55a1a6c4aaf9f92b311c54ba1923aef0ba7
source:
  - path: "frontend/src/components/downloads/DepsTaskCard.vue"
apis:
  - protocol: rpc
    path: "downloads.DepsTaskCard.title"
    description:
      zh: >
          组件入参 title。
          
      en: >
          Component prop title.
          
  - protocol: rpc
    path: "downloads.DepsTaskCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "downloads.DepsTaskCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "downloads.DepsTaskCard.badge"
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
