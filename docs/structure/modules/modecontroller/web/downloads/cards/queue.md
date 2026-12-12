---
uid: dcefa608
id: modecontroller.web.downloads.cards.queue
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "下载队列卡", en: "Download queue"}
description:
  zh: >
      控制条（暂停 / 终止 / 继续 / 清除）+ 队列项列表。
      
  en: >
      Controls plus queue items.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.629Z"
fingerprint: 761d26ab2cee93d4c52c4414e111bdb54ff9cadfae0f8d3363a2820eb3a40532
source:
  - path: "frontend/src/components/downloads/QueueCard.vue"
apis: []
deps:
  - kind: event
    to: modecontroller.web.downloads.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
