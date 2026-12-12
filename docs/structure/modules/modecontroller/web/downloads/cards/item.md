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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.992Z"
fingerprint: 25a450d7a9d727a7c4032f40c973434d1280e67d31755604e9871808b0ce935d
source:
  - path: "frontend/src/components/downloads/QueueItem.vue"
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
