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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.001Z"
fingerprint: 01ed90fae489505e80879771272896eda069d4224bbd62c6f66e0a44a128b2da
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
