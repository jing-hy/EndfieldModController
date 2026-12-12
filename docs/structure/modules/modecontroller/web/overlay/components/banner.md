---
uid: fe55cfb4
id: modecontroller.web.overlay.components.banner
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "重载提示条", en: "Overlay banner"}
description:
  zh: >
      刚切过档后提示松开 Alt / 等待重载。
      
  en: >
      Post-apply hint banner.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.002Z"
fingerprint: 5b429595f2e9528bf1a2a7e7cb6f61f9d68ebc6b45976ce638529d24b3b1de34
source:
  - path: "frontend/src/overlay/components/OverlayBanner.vue"
apis:
  - protocol: rpc
    path: "components.OverlayBanner.text"
    description:
      zh: >
          组件入参 text。
          
      en: >
          Component prop text.
          
  - protocol: rpc
    path: "components.OverlayBanner.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "components.OverlayBanner.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
