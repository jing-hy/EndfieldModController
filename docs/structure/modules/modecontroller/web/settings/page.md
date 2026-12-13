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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.034Z"
fingerprint: 5b0713731c2ed7b5caca20f1f1e26602314ba6dd0d44986fa41d6a8a17d96556
source:
  - path: "frontend/src/pages/SettingsPage.vue"
apis:
  - protocol: file
    path: "SettingsPage"
    description:
      zh: >
          纯数据/配置：设置页装配；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Settings page assembly); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.settings.sections
    label: {zh: "装配八个分区", en: "Assembles eight sections"}
  - kind: call
    to: modecontroller.web.viewmodels.use-settings
    label: {zh: "取得状态与保存动作", en: "Gets state and save actions"}
---
