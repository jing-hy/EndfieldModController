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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:17.179Z"
fingerprint: 9df73b9ad761913540897212364ac229905d7310379e2839941acd397e0054cb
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
