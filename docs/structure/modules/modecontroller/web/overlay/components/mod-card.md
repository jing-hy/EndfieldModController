---
uid: 0b4338e5
id: modecontroller.web.overlay.components.mod-card
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "Mod 卡", en: "Overlay mod card"}
description:
  zh: >
      封面、名字、可切换项数、进入二级。
      
  en: >
      Cover, name, switchable count.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.003Z"
fingerprint: 683300f40e666f8dd8501ee5a032b4eed38b6508b6235bbf3f90a7de17cb6173
source:
  - path: "frontend/src/overlay/components/OverlayModCard.vue"
apis:
  - protocol: rpc
    path: "components.OverlayModCard.card"
    description:
      zh: >
          组件入参 card。
          
      en: >
          Component prop card.
          
  - protocol: rpc
    path: "components.OverlayModCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayModCard.required"
    description:
      zh: >
          组件入参 required。
          
      en: >
          Component prop required.
          
  - protocol: rpc
    path: "components.OverlayModCard.open"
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
