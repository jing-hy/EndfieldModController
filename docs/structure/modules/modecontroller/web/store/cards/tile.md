---
uid: d4e330e8
id: modecontroller.web.store.cards.tile
parent: modecontroller.web.store.cards
tags: [frontend]
name: {zh: "商城卡片", en: "Store tile"}
description:
  zh: >
      封面两档、R18 两态、徽章、统计、下载与详情入口。
      
  en: >
      Cover tiers, R18 states, badges, actions.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.021Z"
fingerprint: ca4d7bf5447e72bf418d1d3dc4a55deb067ed6077c41c7c547673fc39088810b
source:
  - path: "frontend/src/components/store/StoreTile.vue"
apis:
  - protocol: rpc
    path: "store.StoreTile.item"
    description:
      zh: >
          组件入参 item。
          
      en: >
          Component prop item.
          
  - protocol: rpc
    path: "store.StoreTile.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "store.StoreTile.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "store.StoreTile.open"
    description:
      zh: >
          组件事件 open。
          
      en: >
          Component event open.
          
  - protocol: rpc
    path: "store.StoreTile.download"
    description:
      zh: >
          组件事件 download。
          
      en: >
          Component event download.
          
deps:
  - kind: event
    to: modecontroller.web.store.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
