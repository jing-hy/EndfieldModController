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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.998Z"
fingerprint: 60f8ba326045571da4c7e83d71caab31b13af14174f2497769228df561e9fb54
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
