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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.093Z"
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
