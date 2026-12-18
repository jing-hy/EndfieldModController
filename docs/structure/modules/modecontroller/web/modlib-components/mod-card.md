---
uid: b3000007
id: modecontroller.web.modlib-components.mod-card
parent: modecontroller.web.modlib-components
tags: [frontend, ui]
name: {zh: "Mod 卡", en: "Mod Card"}
description:
  zh: >
      一张 Mod：封面 / 名字 / 状态与分类徽章 / 条件徽章 / 重复标记 / 开关 / ⋯。
      
  en: >
      One mod card.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.757Z"
fingerprint: f9e44c634a3a4b82ce8d1ecb25cb5e76e6002f85d58132183c10aa6333d5428f
source:
  - path: "frontend/src/components/modlib/ModCard.vue"
apis:
  - protocol: rpc
    path: "modlib.ModCard.mod"
    description:
      zh: >
          组件入参 mod。
          
      en: >
          Component prop mod.
          
  - protocol: rpc
    path: "modlib.ModCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "modlib.ModCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "modlib.ModCard.toggle"
    description:
      zh: >
          组件事件 toggle。
          
      en: >
          Component event toggle.
          
  - protocol: rpc
    path: "modlib.ModCard.menu"
    description:
      zh: >
          组件事件 menu。
          
      en: >
          Component event menu.
          
  - protocol: rpc
    path: "modlib.ModCard.menu-away"
    description:
      zh: >
          组件事件 menu-away。
          
      en: >
          Component event menu-away.
          
---
