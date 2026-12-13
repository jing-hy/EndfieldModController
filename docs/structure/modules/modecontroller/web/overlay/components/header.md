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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.032Z"
fingerprint: 8aa86812481fc800ca87ac4f64b571bfa240779fb7903346e1b7f330bf3dd131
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
