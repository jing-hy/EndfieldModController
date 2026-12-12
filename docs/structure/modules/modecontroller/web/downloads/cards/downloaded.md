---
uid: 1d4bb43e
id: modecontroller.web.downloads.cards.downloaded
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "已下载卡", en: "Downloaded card"}
description:
  zh: >
      本次运行内已入库的条目与打开目录。
      
  en: >
      Items finished this session.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:50.067Z"
fingerprint: f55b591078ab86d72baab4e1986a1ab6940630f16065ba6a5cf70595dabfc3ad
source:
  - path: "frontend/src/components/downloads/DownloadedCard.vue"
apis:
  - protocol: rpc
    path: "downloads.DownloadedCard.items"
    description:
      zh: >
          组件入参 items。
      en: >
          Component prop items.
  - protocol: rpc
    path: "downloads.DownloadedCard.type"
    description:
      zh: >
          组件入参 type。
      en: >
          Component prop type.
  - protocol: rpc
    path: "downloads.DownloadedCard.default"
    description:
      zh: >
          组件入参 default。
      en: >
          Component prop default.
  - protocol: rpc
    path: "downloads.DownloadedCard.open-path"
    description:
      zh: >
          组件事件 open-path。
      en: >
          Component event open-path.
deps:
  - kind: event
    to: modecontroller.web.downloads.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
