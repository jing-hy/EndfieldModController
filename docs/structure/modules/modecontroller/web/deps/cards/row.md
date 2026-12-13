---
uid: 44bf9baf
id: modecontroller.web.deps.cards.row
parent: modecontroller.web.deps.cards
tags: [frontend]
name: {zh: "组件状态行", en: "Dependency row"}
description:
  zh: >
      组件名、版本、备注、行内动作与状态徽章。
      
  en: >
      One component row.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.026Z"
fingerprint: 0d05ddc86fc38c47e2d708f876368e36732d3b22439519a1fa16010105b6e1f3
source:
  - path: "frontend/src/components/deps/DepRow.vue"
apis:
  - protocol: rpc
    path: "deps.DepRow.component"
    description:
      zh: >
          组件入参 component。
          
      en: >
          Component prop component.
          
  - protocol: rpc
    path: "deps.DepRow.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "deps.DepRow.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "deps.DepRow.update"
    description:
      zh: >
          组件事件 update。
          
      en: >
          Component event update.
          
  - protocol: rpc
    path: "deps.DepRow.variant"
    description:
      zh: >
          组件事件 variant。
          
      en: >
          Component event variant.
          
deps:
  - kind: event
    to: modecontroller.web.deps.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
