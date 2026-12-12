---
uid: bab15840
id: modecontroller.web.overlay.page
parent: modecontroller.web.overlay
tags: [frontend, overlay]
name: {zh: "面板装配", en: "Overlay assembly"}
description:
  zh: >
      只装配标题栏 / 首次说明 / 提示条 / 列表 / 页脚 / toast，吃属性发事件（71 行）。
      
  en: >
      Assembles the panel from ten components only.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.636Z"
fingerprint: e8bb05b621a90b030fff0814bd3332726b256501b5cf9060339719f049ed12b5
source:
  - path: "frontend/src/overlay/OverlayApp.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.overlay.components
    label: {zh: "装配十个组件", en: "Assembles ten components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-overlay
    label: {zh: "取得状态与动作", en: "Gets state and actions"}
---
