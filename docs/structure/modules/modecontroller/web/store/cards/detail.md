---
uid: c08aae00
id: modecontroller.web.store.cards.detail
parent: modecontroller.web.store.cards
tags: [frontend]
name: {zh: "商城详情", en: "Store detail"}
description:
  zh: >
      返回条、预览图横排、信息/简介/更新/文件。
      
  en: >
      Back bar, previews, info blocks.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.037Z"
fingerprint: 23ecd59b6716fcb760c7ec5d3864743bef8ff6d94d44c975968acb702c1edb24
source:
  - path: "frontend/src/components/store/StoreDetailView.vue"
apis:
  - protocol: rpc
    path: "store.StoreDetailView.detail"
    description:
      zh: >
          组件入参 detail。
          
      en: >
          Component prop detail.
          
  - protocol: rpc
    path: "store.StoreDetailView.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "store.StoreDetailView.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "store.StoreDetailView.back"
    description:
      zh: >
          组件事件 back。
          
      en: >
          Component event back.
          
  - protocol: rpc
    path: "store.StoreDetailView.download"
    description:
      zh: >
          组件事件 download。
          
      en: >
          Component event download.
          
  - protocol: rpc
    path: "store.StoreDetailView.open-page"
    description:
      zh: >
          组件事件 open-page。
          
      en: >
          Component event open-page.
          
deps:
  - kind: event
    to: modecontroller.web.store.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
