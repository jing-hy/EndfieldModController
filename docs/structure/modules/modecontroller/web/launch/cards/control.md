---
uid: 13d59273
id: modecontroller.web.launch.cards.control
parent: modecontroller.web.launch.cards
tags: [frontend]
name: {zh: "启动控制卡", en: "Launch control card"}
description:
  zh: >
      状态徽章 + 状态行 + 主操作（一键启动 / 热重载）+ 启动阶段。
      
  en: >
      Status, primary action, stage chip.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.030Z"
fingerprint: cdfa362c656c1de1ac30913ed8d3f85729b4a5d9e9caebbe6cd7c191c3fa2f11
source:
  - path: "frontend/src/components/launch/LaunchControlCard.vue"
apis:
  - protocol: rpc
    path: "launch.LaunchControlCard.status"
    description:
      zh: >
          组件入参 status。
          
      en: >
          Component prop status.
          
  - protocol: rpc
    path: "launch.LaunchControlCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "launch.LaunchControlCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "launch.LaunchControlCard.launch"
    description:
      zh: >
          组件事件 launch。
          
      en: >
          Component event launch.
          
  - protocol: rpc
    path: "launch.LaunchControlCard.hot-reload"
    description:
      zh: >
          组件事件 hot-reload。
          
      en: >
          Component event hot-reload.
          
deps:
  - kind: event
    to: modecontroller.web.launch.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
