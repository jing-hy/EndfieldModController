---
uid: fc1acabe
id: modecontroller.web.deps.cards.toolbar
parent: modecontroller.web.deps.cards
tags: [frontend]
name: {zh: "依赖操作条", en: "Dependency toolbar"}
description:
  zh: >
      六个入口：补齐 / 检查状态 / 检查并补齐 / 重新扫描 / 导入依赖包 / 去下载页。
      
  en: >
      Six entry points.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.982Z"
fingerprint: 4c7e2dc1f158bb9b3b32958a1fc22ba093385b5b8e5dcf0b8a3cf56c8d8736bd
source:
  - path: "frontend/src/components/deps/DepsToolbar.vue"
apis:
  - protocol: rpc
    path: "deps.DepsToolbar.busy"
    description:
      zh: >
          组件入参 busy。
          
      en: >
          Component prop busy.
          
  - protocol: rpc
    path: "deps.DepsToolbar.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "deps.DepsToolbar.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "deps.DepsToolbar.start"
    description:
      zh: >
          组件事件 start。
          
      en: >
          Component event start.
          
  - protocol: rpc
    path: "deps.DepsToolbar.import-bundle"
    description:
      zh: >
          组件事件 import-bundle。
          
      en: >
          Component event import-bundle.
          
deps:
  - kind: event
    to: modecontroller.web.deps.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
