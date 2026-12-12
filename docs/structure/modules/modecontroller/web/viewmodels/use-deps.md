---
uid: 26afd64e
id: modecontroller.web.viewmodels.use-deps
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "依赖页编排", en: "Dependency flow"}
description:
  zh: >
      1200ms 轮询、六个入口的动作、失败重试与文案。
      
  en: >
      Polling, six actions, retry.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.645Z"
fingerprint: 9cd164a827d8740a638040c7fe3db968e6084ced89f324a1737515438a241c48
source:
  - path: "frontend/src/viewmodels/useDeps.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.deps
    label: {zh: "调判断", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.viewmodels.use-mod-download-watch
    label: {zh: "挂下载边沿提醒", en: "Watches download edges"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
