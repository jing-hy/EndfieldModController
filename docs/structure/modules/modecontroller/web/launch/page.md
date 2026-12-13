---
uid: 8fc01757
id: modecontroller.web.launch.page
parent: modecontroller.web.launch
tags: [frontend]
name: {zh: "启动页装配", en: "Launch page"}
description:
  zh: >
      只装配四张卡（控制 / 注入开关 / 诊断工具 / 日志），吃属性发事件。
      
  en: >
      Assembles four cards only.
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T07:51:43.399Z"
fingerprint: adfb927e35c88bcf67ac9193e426765d241dff92f6e38caa071d8fbcafb34207
source:
  - path: "frontend/src/pages/LaunchPage.vue"
apis:
  - protocol: file
    path: "LaunchPage"
    description:
      zh: >
          纯数据/配置：启动页装配；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Launch page); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.launch.cards
    label: {zh: "装配四张卡片", en: "Assembles four cards"}
  - kind: call
    to: modecontroller.web.viewmodels.use-launch
    label: {zh: "取得这一屏的状态与动作", en: "Gets view state and actions"}
---
