---
uid: 85efe53a
id: modecontroller.web.downloads.page
parent: modecontroller.web.downloads
tags: [frontend]
name: {zh: "下载页装配", en: "Downloads page"}
description:
  zh: >
      只装配下载卡 / 汇总 / 队列 / 已下载 / 三类任务卡。
      
  en: >
      Assembles all download cards.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.629Z"
fingerprint: 8aa1455a779ab1d2f11022b67926887b2d9e523afa796a842d20a70a57b37124
source:
  - path: "frontend/src/pages/DownloadsPage.vue"
apis: []
deps:
  - kind: call
    to: modecontroller.web.downloads.cards
    label: {zh: "装配七块组件", en: "Assembles seven components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-downloads
    label: {zh: "取得快照与控制动作", en: "Gets snapshots and controls"}
---
