---
uid: fb9a3dcc
id: modecontroller.web.overlay.components.mod-list
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "Mod 列表", en: "Overlay mod list"}
description:
  zh: >
      一级列表：每个 Mod 一张卡。
      
  en: >
      Level-one mod cards.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.033Z"
fingerprint: 42cc80dba3fdc08c57842c7053ebb36cd030a1354bda193cecf70f2c77f84b7b
source:
  - path: "frontend/src/overlay/components/OverlayModList.vue"
apis:
  - protocol: rpc
    path: "components.OverlayModList.cards"
    description:
      zh: >
          组件入参 cards。
          
      en: >
          Component prop cards.
          
  - protocol: rpc
    path: "components.OverlayModList.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayModList.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "components.OverlayModList.open"
    description:
      zh: >
          组件事件 open。
          
      en: >
          Component event open.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
