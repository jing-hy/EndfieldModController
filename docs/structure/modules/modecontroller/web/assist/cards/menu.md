---
uid: 9c83aff7
id: modecontroller.web.assist.cards.menu
parent: modecontroller.web.assist.cards
tags: [frontend]
name: {zh: "辅助菜单", en: "Assist menu"}
description:
  zh: >
      就地菜单（更换角色 / 移动 / 打开目录 / 删除）。
      
  en: >
      In-place menu.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.022Z"
fingerprint: 0873a945eeca94cd2a279703a04414c703dde0f8353107f074cb5051df855cb7
source:
  - path: "frontend/src/components/assist/AssistMenu.vue"
apis:
  - protocol: rpc
    path: "assist.AssistMenu.menu"
    description:
      zh: >
          组件入参 menu。
          
      en: >
          Component prop menu.
          
  - protocol: rpc
    path: "assist.AssistMenu.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "assist.AssistMenu.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "assist.AssistMenu.act"
    description:
      zh: >
          组件事件 act。
          
      en: >
          Component event act.
          
  - protocol: rpc
    path: "assist.AssistMenu.close"
    description:
      zh: >
          组件事件 close。
          
      en: >
          Component event close.
          
  - protocol: rpc
    path: "assist.AssistMenu.hover-in"
    description:
      zh: >
          组件事件 hover-in。
          
      en: >
          Component event hover-in.
          
deps:
  - kind: event
    to: modecontroller.web.assist.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
