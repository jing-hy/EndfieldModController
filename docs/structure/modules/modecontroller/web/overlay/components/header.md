---
uid: "82446775"
id: modecontroller.web.overlay.components.header
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "标题栏", en: "Overlay header"}
description:
  zh: >
      标题、N 项可切换角标、状态点、收起。
      
  en: >
      Title, count, state dot, close.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.003Z"
fingerprint: 080319220c4ded06f321515db476c4603f9f8aea25bacc51a644151a58aef9c1
source:
  - path: "frontend/src/overlay/components/OverlayHeader.vue"
apis:
  - protocol: rpc
    path: "components.OverlayHeader.count"
    description:
      zh: >
          组件入参 count。
          
      en: >
          Component prop count.
          
  - protocol: rpc
    path: "components.OverlayHeader.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayHeader.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "components.OverlayHeader.tone"
    description:
      zh: >
          组件入参 tone。
          
      en: >
          Component prop tone.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
