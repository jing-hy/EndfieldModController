---
uid: 00cba0f9
id: modecontroller.web.overlay.components.mod-detail
parent: modecontroller.web.overlay.components
tags: [frontend, overlay]
name: {zh: "Mod 详情", en: "Overlay mod detail"}
description:
  zh: >
      二级：返回条 + 该 Mod 的动作行。
      
  en: >
      Level-two detail with back bar.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:03.403Z"
fingerprint: 9375e8ab4ef0024daf94e97018c0e61c70ca94ee3f3ebae9e3af91b10577c1fe
source:
  - path: "frontend/src/overlay/components/OverlayModDetail.vue"
apis:
  - protocol: rpc
    path: "components.OverlayModDetail.title"
    description:
      zh: >
          组件入参 title。
      en: >
          Component prop title.
  - protocol: rpc
    path: "components.OverlayModDetail.type"
    description:
      zh: >
          组件入参 type。
      en: >
          Component prop type.
  - protocol: rpc
    path: "components.OverlayModDetail.default"
    description:
      zh: >
          组件入参 default。
      en: >
          Component prop default.
  - protocol: rpc
    path: "components.OverlayModDetail.subtitle"
    description:
      zh: >
          组件入参 subtitle。
      en: >
          Component prop subtitle.
deps:
  - kind: event
    to: modecontroller.web.overlay.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
