---
uid: 03f7d4fd
id: modecontroller.web.overlay.components.intro
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "首次说明", en: "Overlay intro"}
description:
  zh: >
      免责与用法整页说明 + 我知道了。
      
  en: >
      First-run disclaimer and usage.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.003Z"
fingerprint: 534632479242ecb0631a7ae3df59a241cfa5e7c0ac003bef97153a044ac016ef
source:
  - path: "frontend/src/overlay/components/OverlayIntro.vue"
apis:
  - protocol: rpc
    path: "components.OverlayIntro.hotkey"
    description:
      zh: >
          组件入参 hotkey。
          
      en: >
          Component prop hotkey.
          
  - protocol: rpc
    path: "components.OverlayIntro.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayIntro.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "components.OverlayIntro.confirm"
    description:
      zh: >
          组件事件 confirm。
          
      en: >
          Component event confirm.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
