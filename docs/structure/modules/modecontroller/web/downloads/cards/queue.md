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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:31.875Z"
fingerprint: d74e0d37fbecb7d3350029df15bea8a6c8009a456ea14ade3d607f2df31f219e
source:
  - path: "frontend/src/components/downloads/QueueCard.vue"
apis: []
deps:
  - kind: event
    to: modecontroller.web.downloads.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
