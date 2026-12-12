---
uid: c3218546
id: modecontroller.web.overlay.components.toast
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "面板提示", en: "Overlay toast"}
description:
  zh: >
      面板内的短提示（不抢焦点）。
      
  en: >
      Short in-panel toast.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.005Z"
fingerprint: bd6e61d11907a1fe2c5a68f4ebeff784e3d6fa00f45e5dc05884a1901ed8bb45
source:
  - path: "frontend/src/overlay/components/OverlayToast.vue"
apis:
  - protocol: rpc
    path: "components.OverlayToast.text"
    description:
      zh: >
          组件入参 text。
          
      en: >
          Component prop text.
          
  - protocol: rpc
    path: "components.OverlayToast.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayToast.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "components.OverlayToast.tone"
    description:
      zh: >
          组件入参 tone。
          
      en: >
          Component prop tone.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
