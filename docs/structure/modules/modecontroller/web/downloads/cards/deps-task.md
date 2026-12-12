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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.991Z"
fingerprint: 5f25d10db51bf9dc0fac5838db9500dffc35264ea71468429df9c8656946f22f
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
