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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.993Z"
fingerprint: 761d26ab2cee93d4c52c4414e111bdb54ff9cadfae0f8d3363a2820eb3a40532
source:
  - path: "frontend/src/components/downloads/QueueCard.vue"
apis:
  - protocol: rpc
    path: "downloads.QueueCard.task"
    description:
      zh: >
          组件入参 task。
          
      en: >
          Component prop task.
          
  - protocol: rpc
    path: "downloads.QueueCard.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "downloads.QueueCard.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "downloads.QueueCard.pending"
    description:
      zh: >
          组件入参 pending。
          
      en: >
          Component prop pending.
          
deps:
  - kind: event
    to: modecontroller.web.downloads.page
    label: {zh: "由页面传属性、发事件", en: "Driven by the page"}
---
