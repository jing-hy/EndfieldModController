---
uid: ed0a70ad
id: modecontroller.web.assist.cards.row
parent: modecontroller.web.assist.cards
tags: [frontend]
name: {zh: "辅助行", en: "Assist row"}
description:
  zh: >
      列表态的一行（名字、开关、⋯）。
      
  en: >
      Assist list row.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.022Z"
fingerprint: aa02a875b54e77d30450785e0de0d58ee07d1b00918bf111ce2a49c54df7fc41
source:
  - path: "frontend/src/components/assist/AssistRow.vue"
apis:
  - protocol: rpc
    path: "assist.AssistRow.mod"
    description:
      zh: >
          组件入参 mod。
          
      en: >
          Component prop mod.
          
  - protocol: rpc
    path: "assist.AssistRow.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "assist.AssistRow.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "assist.AssistRow.toggle"
    description:
      zh: >
          组件事件 toggle。
          
      en: >
          Component event toggle.
          
  - protocol: rpc
    path: "assist.AssistRow.menu"
    description:
      zh: >
          组件事件 menu。
          
      en: >
          Component event menu.
          
  - protocol: rpc
    path: "assist.AssistRow.menu-away"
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
