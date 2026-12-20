---
uid: 62c55d55
id: modecontroller.web.downloads.cards.item
parent: modecontroller.web.downloads.cards
tags: [frontend]
name: {zh: "队列项", en: "Queue item"}
description:
  zh: >
      封面、标题、进度、速度、停滞与失败提示。
      
  en: >
      One queue item.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 985e1d2cc13079c28b2a4439affc0db38457f62c8395870c0a2b87d5aa7ae0c4
source:
  - path: "frontend/src/components/downloads/QueueItem.vue"
    line: 1
    end_line: 89
apis:
  - protocol: rpc
    path: "downloads.QueueItem.item"
    description:
      zh: >
          组件入参 item。
          
      en: >
          Component prop item.
          
  - protocol: rpc
    path: "downloads.QueueItem.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "downloads.QueueItem.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
deps:
  - kind: event
    to: modecontroller.web.downloads.cards.queue
    label: {zh: "由队列渲染单项", en: "Rendered by queue"}
---
