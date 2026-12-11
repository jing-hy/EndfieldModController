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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:30.953Z"
fingerprint: 81c2bbf60d37e0670aec5e2fed28096570793d66c72cd0241219b3e4605e12d9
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
