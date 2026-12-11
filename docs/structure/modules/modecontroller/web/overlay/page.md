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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:09:09.343Z"
fingerprint: bfe34f6e430d9e4a2a679af8eddc202088e6fce901b9c72f7f061ea8b0ecfdce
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
