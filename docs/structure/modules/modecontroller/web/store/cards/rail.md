---
uid: 3cabdfbb
id: modecontroller.web.store.cards.rail
parent: modecontroller.web.store.cards
tags: [frontend]
name: {zh: "商城分类栏", en: "Store category rail"}
description:
  zh: >
      全部 / 根分类 / 角色的选中与计数。
      
  en: >
      Categories and characters with counts.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.021Z"
fingerprint: 7f7db037dcf286306a27ba6f807e1b642f2e205da00485eba4d462115bc506b3
source:
  - path: "frontend/src/components/store/StoreRail.vue"
apis:
  - protocol: rpc
    path: "store.StoreRail.total"
    description:
      zh: >
          组件入参 total。
          
      en: >
          Component prop total.
          
  - protocol: rpc
    path: "store.StoreRail.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "store.StoreRail.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "store.StoreRail.roots"
    description:
      zh: >
          组件入参 roots。
          
      en: >
          Component prop roots.
          
deps:
  - kind: event
    to: modecontroller.web.store.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
