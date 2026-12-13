---
uid: f8373118
id: modecontroller.web.assist.cards.tile
parent: modecontroller.web.assist.cards
tags: [frontend]
name: {zh: "辅助卡", en: "Assist tile"}
description:
  zh: >
      辅助 Mod 的卡片单元（封面、开关、⋯）。
      
  en: >
      Assist mod tile.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.022Z"
fingerprint: fd11c56979de554bcc8b3c3e11b8886c8ff2adeff84a05d99e5372bb7c94c940
source:
  - path: "frontend/src/components/assist/AssistTile.vue"
apis:
  - protocol: rpc
    path: "assist.AssistTile.mod"
    description:
      zh: >
          组件入参 mod。
          
      en: >
          Component prop mod.
          
  - protocol: rpc
    path: "assist.AssistTile.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "assist.AssistTile.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "assist.AssistTile.toggle"
    description:
      zh: >
          组件事件 toggle。
          
      en: >
          Component event toggle.
          
  - protocol: rpc
    path: "assist.AssistTile.menu"
    description:
      zh: >
          组件事件 menu。
          
      en: >
          Component event menu.
          
  - protocol: rpc
    path: "assist.AssistTile.menu-away"
    description:
      zh: >
          组件事件 menu-away。
          
      en: >
          Component event menu-away.
          
deps:
  - kind: event
    to: modecontroller.web.assist.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
