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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.029Z"
fingerprint: fa2a14852fd9d5b9f59b83f7b37b671f11319c7983ee5385a0d06062db83e7a2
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
