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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 743ad8de4a6a2a93a0e60c6a5ff185d5074054a9252b1114f6f175d68ed3812a
source:
  - path: "frontend/src/viewmodels/useStore.ts"
    line: 1
    end_line: 950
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
