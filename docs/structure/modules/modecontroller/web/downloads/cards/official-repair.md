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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:42:32.044Z"
fingerprint: d18c9d0dc0d5c1d009c34b38fa5f3e55052db51c92d95d43db5127f3c63a9f51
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
