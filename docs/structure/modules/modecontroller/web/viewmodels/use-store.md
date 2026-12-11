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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.106Z"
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
