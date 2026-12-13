---
uid: d27ca230
id: modecontroller.web.store.cards.lightbox
parent: modecontroller.web.store.cards
tags: [frontend]
name: {zh: "大图灯箱", en: "Store lightbox"}
description:
  zh: >
      大图 + 取不回来时的一句实话。
      
  en: >
      Full-size image viewer.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.037Z"
fingerprint: cc70b4d3fa24ba0f6caec1300605076930e0391891015b6dd6f915808a608016
source:
  - path: "frontend/src/components/store/StoreLightbox.vue"
apis:
  - protocol: rpc
    path: "store.StoreLightbox.src"
    description:
      zh: >
          组件入参 src。
          
      en: >
          Component prop src.
          
  - protocol: rpc
    path: "store.StoreLightbox.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "store.StoreLightbox.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "store.StoreLightbox.slow"
    description:
      zh: >
          组件入参 slow。
          
      en: >
          Component prop slow.
          
deps:
  - kind: event
    to: modecontroller.web.store.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
