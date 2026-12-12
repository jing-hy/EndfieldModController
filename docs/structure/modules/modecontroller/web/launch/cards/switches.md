---
uid: f4ff6c4c
id: modecontroller.web.launch.cards.switches
parent: modecontroller.web.launch.cards
tags: [frontend]
name: {zh: "注入开关卡", en: "Injection switches card"}
description:
  zh: >
      八行开关（轻量版五行），总闸强调、锁行禁用。
      
  en: >
      Switch rows with master emphasis and locked rows.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.997Z"
fingerprint: 1445db7a6c4233cf5aaeef4a0e29f701c86b589b3f81b7d02bad9dc08d5fd359
source:
  - path: "frontend/src/components/launch/InjectionSwitchCard.vue"
apis:
  - protocol: rpc
    path: "launch.InjectionSwitchCard.rows"
    description:
      zh: >
          组件入参 rows。
          
      en: >
          Component prop rows.
          
  - protocol: rpc
    path: "launch.InjectionSwitchCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "launch.InjectionSwitchCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "launch.InjectionSwitchCard.toggle"
    description:
      zh: >
          组件事件 toggle。
          
      en: >
          Component event toggle.
          
deps:
  - kind: event
    to: modecontroller.web.launch.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
