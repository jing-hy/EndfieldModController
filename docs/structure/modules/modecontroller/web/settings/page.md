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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.651Z"
fingerprint: 91a8a6083e743828a09b51ec9b4902794c7d702efa75e3d7843237038c032727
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
