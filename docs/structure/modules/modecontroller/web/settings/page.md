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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:24.384Z"
fingerprint: 4198c205eeed3bbf69c2dd4312dd4b2c260e756867cb2c351c8a3a07fdbc7198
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
