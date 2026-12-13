---
uid: 18d8b7aa
id: modecontroller.web.viewmodels.use-store
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "商城编排", en: "Store flow"}
description:
  zh: >
      攒批取图、轮询认输、详情请求作废、滚动恢复、搜索防抖。
      
  en: >
      Image batching, polling, scroll restore.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.041Z"
fingerprint: a31b50d41e9c585e90c4e91009e28d8b047edf2d8b7f7d7043ce2eace8f17c30
source:
  - path: "frontend/src/viewmodels/useStore.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useStore.useStore"
    description:
      zh: >
          useStore 的对外入口。
          
      en: >
          Public entry useStore of Store flow.
          
deps:
  - kind: call
    to: modecontroller.web.domain.store
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
