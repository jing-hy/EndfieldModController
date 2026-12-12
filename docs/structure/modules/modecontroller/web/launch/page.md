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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.630Z"
fingerprint: 60f8ba326045571da4c7e83d71caab31b13af14174f2497769228df561e9fb54
source:
  - path: "frontend/src/pages/LaunchPage.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.launch.cards
    label: {zh: "装配四张卡片", en: "Assembles four cards"}
  - kind: call
    to: modecontroller.web.viewmodels.use-launch
    label: {zh: "取得这一屏的状态与动作", en: "Gets view state and actions"}
---
