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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.775Z"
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
