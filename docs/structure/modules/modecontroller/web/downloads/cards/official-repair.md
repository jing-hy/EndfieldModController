---
uid: 3dd5a463
id: modecontroller.web.downloads.cards.official-repair
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "官方修复卡", en: "Official repair card"}
description:
  zh: >
      逐文件状态与仍不一致的警告行。
      
  en: >
      Per-file repair status.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.029Z"
fingerprint: cfc58001b2d42b001e42013ef4a46ca54d652ff658b816c66cfb6f62fa3a9cff
source:
  - path: "frontend/src/components/downloads/OfficialRepairCard.vue"
apis:
  - protocol: rpc
    path: "downloads.OfficialRepairCard.title"
    description:
      zh: >
          组件入参 title。
          
      en: >
          Component prop title.
          
  - protocol: rpc
    path: "downloads.OfficialRepairCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "downloads.OfficialRepairCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "downloads.OfficialRepairCard.badge"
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
