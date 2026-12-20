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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: af61d16241be39006efefd883776bfcaabaaf41cebefdf06d798015a5c3bb25c
source:
  - path: "frontend/src/pages/DownloadsPage.vue"
    line: 1
    end_line: 134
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
