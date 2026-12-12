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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.792Z"
fingerprint: ff3da37af3a1dd30d45978383c42ad25d353910f683d7f3ccb1364303b3b639d
source:
  - path: "frontend/src/viewmodels/useStore.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.store
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
