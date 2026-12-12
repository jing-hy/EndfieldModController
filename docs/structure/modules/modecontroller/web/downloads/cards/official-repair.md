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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:51.397Z"
fingerprint: 5c20cf72643229dfecc2322227eba8ae823873f686b366ebb96b1e69d2011086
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
