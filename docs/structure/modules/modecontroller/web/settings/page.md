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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 53d7f95f75ab5d1724fd26905dc955089f27245cb04a5ab5c23c03378dae11f0
source:
  - path: "frontend/src/pages/SettingsPage.vue"
    line: 1
    end_line: 133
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
