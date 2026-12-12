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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.004Z"
fingerprint: 64de769a9228cfdc334777057bab5b462861736e9e30035fcef8bf15a8f66c91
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
