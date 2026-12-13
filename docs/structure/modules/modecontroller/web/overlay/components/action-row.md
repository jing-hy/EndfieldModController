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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.032Z"
fingerprint: 6ecb83f15cba762b9f3b16195342c0ac13014c8ad2e696e6c4b866b0cb60067f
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
