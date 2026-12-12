---
uid: 7d7a9168
id: modecontroller.web.launch.cards.tools
parent: modecontroller.web.launch.cards
tags: [frontend]
name: {zh: "诊断工具卡", en: "Launch tools card"}
description:
  zh: >
      四个次操作 + 渲染 API 警告标签。
      
  en: >
      Four secondary actions and render API notice.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.997Z"
fingerprint: 8b76418bcea42ca1d9638e283f1d0f03489965eb9ab98af2c322fee02b29d8ac
source:
  - path: "frontend/src/components/launch/LaunchToolsCard.vue"
apis:
  - protocol: rpc
    path: "launch.LaunchToolsCard.notice"
    description:
      zh: >
          组件入参 notice。
          
      en: >
          Component prop notice.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.tone"
    description:
      zh: >
          组件入参 tone。
          
      en: >
          Component prop tone.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.run"
    description:
      zh: >
          组件事件 run。
          
      en: >
          Component event run.
          
  - protocol: rpc
    path: "launch.LaunchToolsCard.integrity"
    description:
      zh: >
          组件事件 integrity。
          
      en: >
          Component event integrity.
          
deps:
  - kind: event
    to: modecontroller.web.launch.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
