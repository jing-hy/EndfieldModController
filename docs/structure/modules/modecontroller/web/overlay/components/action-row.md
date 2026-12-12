---
uid: efd4ad9a
id: modecontroller.web.overlay.components.action-row
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "动作行", en: "Overlay action row"}
description:
  zh: >
      一行一档：当前档位、灰行与原因、点击切下一档。
      
  en: >
      One row per action tier.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.001Z"
fingerprint: 0536c828e932cdd0ccec93ddb36531af1381ec7d908243d163eb0597c7f73b19
source:
  - path: "frontend/src/overlay/components/OverlayActionRow.vue"
apis:
  - protocol: rpc
    path: "components.OverlayActionRow.row"
    description:
      zh: >
          组件入参 row。
          
      en: >
          Component prop row.
          
  - protocol: rpc
    path: "components.OverlayActionRow.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayActionRow.required"
    description:
      zh: >
          组件入参 required。
          
      en: >
          Component prop required.
          
  - protocol: rpc
    path: "components.OverlayActionRow.activate"
    description:
      zh: >
          组件事件 activate。
          
      en: >
          Component event activate.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
