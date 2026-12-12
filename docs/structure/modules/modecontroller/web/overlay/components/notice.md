---
uid: a6205f40
id: modecontroller.web.overlay.components.notice
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "错误提示", en: "Overlay notice"}
description:
  zh: >
      失败落面板内一行，不弹系统框。
      
  en: >
      Inline error line.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.005Z"
fingerprint: b28fc96a33de04fadc6607ce09e51f9d760d1b23f010d305b3fa070b8aed00d0
source:
  - path: "frontend/src/overlay/components/OverlayNotice.vue"
apis:
  - protocol: rpc
    path: "components.OverlayNotice.title"
    description:
      zh: >
          组件入参 title。
          
      en: >
          Component prop title.
          
  - protocol: rpc
    path: "components.OverlayNotice.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayNotice.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "components.OverlayNotice.next"
    description:
      zh: >
          组件入参 next。
          
      en: >
          Component prop next.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
