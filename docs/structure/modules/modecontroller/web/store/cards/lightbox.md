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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.020Z"
fingerprint: 50b02c5be0a07f0f80b3497b6af886258e5fed131ab4eddc18cef77fc2f99249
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
