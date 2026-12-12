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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.992Z"
fingerprint: b8911cc99afe8431b1ce17200ee0bce3daead7e06ad632cbe1403f948b8f10dd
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
