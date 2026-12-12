---
uid: dd8b4008
id: modecontroller.web.downloads.cards.summary
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "下载汇总卡", en: "Download summary"}
description:
  zh: >
      进行中 / 总速度 / Mod 队列 / 已入库四格。
      
  en: >
      Four summary tiles.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:52.487Z"
fingerprint: 6732865d075ceac1ed1c0091875a414e211f0633d09a5a9eeb8264e735908194
source:
  - path: "frontend/src/components/downloads/DownloadSummaryCard.vue"
apis:
  - protocol: rpc
    path: "downloads.DownloadSummaryCard.state"
    description:
      zh: >
          组件入参 state。
      en: >
          Component prop state.
  - protocol: rpc
    path: "downloads.DownloadSummaryCard.type"
    description:
      zh: >
          组件入参 type。
      en: >
          Component prop type.
  - protocol: rpc
    path: "downloads.DownloadSummaryCard.default"
    description:
      zh: >
          组件入参 default。
      en: >
          Component prop default.
  - protocol: rpc
    path: "downloads.DownloadSummaryCard.badge"
    description:
      zh: >
          组件入参 badge。
      en: >
          Component prop badge.
deps:
  - kind: event
    to: modecontroller.web.downloads.page
    label: {zh: "由页面传属性", en: "Driven by the page"}
---
