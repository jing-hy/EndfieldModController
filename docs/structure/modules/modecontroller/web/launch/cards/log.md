---
uid: cba0378e
id: modecontroller.web.launch.cards.log
parent: modecontroller.web.launch.cards
tags: [frontend]
name: {zh: "运行日志卡", en: "Launch log card"}
description:
  zh: >
      按行着色、贴底自动跟随、清空确认。
      
  en: >
      Toned log lines with follow-the-tail behaviour.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.996Z"
fingerprint: 1010b015876ffe342a59270b8666db6a63bcb09f14d8b36e2b93ba6c75c5e30f
source:
  - path: "frontend/src/components/launch/LaunchLogCard.vue"
apis:
  - protocol: rpc
    path: "launch.LaunchLogCard.text"
    description:
      zh: >
          组件入参 text。
          
      en: >
          Component prop text.
          
  - protocol: rpc
    path: "launch.LaunchLogCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "launch.LaunchLogCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "launch.LaunchLogCard.badge"
    description:
      zh: >
          组件入参 badge。
          
      en: >
          Component prop badge.
          
deps:
  - kind: event
    to: modecontroller.web.launch.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
