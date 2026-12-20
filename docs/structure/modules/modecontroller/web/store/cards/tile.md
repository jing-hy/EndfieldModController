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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: bc515595cbd0ca7d7b950ffcfc115fd042ae71e2af26d41a806285e29e8cae36
source:
  - path: "frontend/src/components/store/StoreTile.vue"
    line: 1
    end_line: 88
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
