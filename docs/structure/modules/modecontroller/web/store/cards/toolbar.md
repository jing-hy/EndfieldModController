---
uid: 005cdd15
id: modecontroller.web.store.cards.toolbar
parent: modecontroller.web.store.cards
tags: [frontend]
name: {zh: "商城工具栏", en: "Store toolbar"}
description:
  zh: >
      搜索 / 排序 / R18 三档 / 索引更新 / 一键更新。
      
  en: >
      Search, sort, R18 tiers, index refresh.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:24.903Z"
fingerprint: 75c2919cb3c58f4a9fa82b5f6cee3c041005bd70d542f833f131628816313a35
source:
  - path: "frontend/src/components/store/StoreToolbar.vue"
apis:
  - protocol: rpc
    path: "store.StoreToolbar.query"
    description:
      zh: >
          组件入参 query。
      en: >
          Component prop query.
  - protocol: rpc
    path: "store.StoreToolbar.type"
    description:
      zh: >
          组件入参 type。
      en: >
          Component prop type.
  - protocol: rpc
    path: "store.StoreToolbar.default"
    description:
      zh: >
          组件入参 default。
      en: >
          Component prop default.
  - protocol: rpc
    path: "store.StoreToolbar.sort"
    description:
      zh: >
          组件入参 sort。
      en: >
          Component prop sort.
deps:
  - kind: event
    to: modecontroller.web.store.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
