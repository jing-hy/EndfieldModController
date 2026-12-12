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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:49.420Z"
fingerprint: 04f3e11f92d7cad8b61b052673ee2bb03b7b51fb32aafabf2a61eaaba16ffbbc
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
