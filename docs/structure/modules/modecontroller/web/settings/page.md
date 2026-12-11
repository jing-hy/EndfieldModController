---
uid: c5def7b1
id: modecontroller.web.settings.page
parent: modecontroller.web.settings
tags: [frontend]
name: {zh: "设置页装配", en: "Settings page assembly"}
description:
  zh: >
      只装配八个分区子组件，把事件转成保存/动作。
      
  en: >
      Assembles the eight sections.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.434Z"
fingerprint: 3d4ca0b518a33e6a5baf2e3a442dfa5dc42cb3409bc36ef0392969bedb5bb766
source:
  - path: "frontend/src/pages/SettingsPage.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.settings.sections
    label: {zh: "装配八个分区", en: "Assembles eight sections"}
  - kind: call
    to: modecontroller.web.viewmodels.use-settings
    label: {zh: "取得状态与保存动作", en: "Gets state and save actions"}
---
