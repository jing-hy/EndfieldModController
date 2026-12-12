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
      
revision: ba25faff386a2e782de9a5920aaef53c9a298a53
updated_at: "2026-12-12T05:02:37.633Z"
fingerprint: 34ac0e36814d5363da2b3128d2a36b6eb2dfbb18a7e9a6dc98ed4dac208c0408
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
