---
uid: b3000008
id: modecontroller.web.modlib-components.item-menu
parent: modecontroller.web.modlib-components
tags: [frontend, ui]
name: {zh: "就地菜单", en: "Item Menu"}
description:
  zh: >
      ⋯ 菜单：只发动作名，定位由页面算。
      
  en: >
      Context menu emitting action names.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.031Z"
fingerprint: 3144a98df924d7fc2cf0e8bb7304d47a3f7e50e8f12ce3ad1737ac595d357c3b
source:
  - path: "frontend/src/components/modlib/ItemMenu.vue"
apis:
  - protocol: rpc
    path: "modlib.ItemMenu.menu"
    description:
      zh: >
          组件入参 menu。
          
      en: >
          Component prop menu.
          
  - protocol: rpc
    path: "modlib.ItemMenu.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "modlib.ItemMenu.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "modlib.ItemMenu.act"
    description:
      zh: >
          组件事件 act。
          
      en: >
          Component event act.
          
  - protocol: rpc
    path: "modlib.ItemMenu.close"
    description:
      zh: >
          组件事件 close。
          
      en: >
          Component event close.
          
  - protocol: rpc
    path: "modlib.ItemMenu.hover-in"
    description:
      zh: >
          组件事件 hover-in。
          
      en: >
          Component event hover-in.
          
---
