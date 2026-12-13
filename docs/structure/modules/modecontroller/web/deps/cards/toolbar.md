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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.026Z"
fingerprint: e1ec9ae4518aba0b96a11b40488cb0aafd016187ef638cccc2782ab765292f55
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
