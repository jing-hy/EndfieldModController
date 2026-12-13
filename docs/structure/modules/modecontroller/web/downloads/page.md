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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.030Z"
fingerprint: 8aa1455a779ab1d2f11022b67926887b2d9e523afa796a842d20a70a57b37124
source:
  - path: "frontend/src/pages/DownloadsPage.vue"
apis:
  - protocol: file
    path: "DownloadsPage"
    description:
      zh: >
          纯数据/配置：下载页装配；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Downloads page); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.web.downloads.cards
    label: {zh: "装配七块组件", en: "Assembles seven components"}
  - kind: call
    to: modecontroller.web.viewmodels.use-downloads
    label: {zh: "取得快照与控制动作", en: "Gets snapshots and controls"}
---
