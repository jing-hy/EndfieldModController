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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 1cb65a2e0c172c9e25a73dac64051e6faca8e0efbd18099bc48a7d7b37c98dd4
source:
  - path: "frontend/src/components/downloads/QueueCard.vue"
    line: 1
    end_line: 81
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
