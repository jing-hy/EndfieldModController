---
uid: e6ed8064
id: modecontroller.web.overlay.components.footer
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "页脚", en: "Overlay footer"}
description:
  zh: >
      热键提示与收起入口。
      
  en: >
      Hotkey hint and close.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.032Z"
fingerprint: 644b6a14ec928a5b76de9d388c8e6362c386af7f2e1c367a7a043cea3a02c16a
source:
  - path: "frontend/src/overlay/components/OverlayFooter.vue"
apis:
  - protocol: rpc
    path: "components.OverlayFooter.reloadBusy"
    description:
      zh: >
          组件入参 reloadBusy。
          
      en: >
          Component prop reloadBusy.
          
  - protocol: rpc
    path: "components.OverlayFooter.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayFooter.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "components.OverlayFooter.gameRunning"
    description:
      zh: >
          组件入参 gameRunning。
          
      en: >
          Component prop gameRunning.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
