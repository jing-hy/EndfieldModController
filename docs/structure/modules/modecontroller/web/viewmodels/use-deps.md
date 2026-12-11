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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.442Z"
fingerprint: a5012328fbcd293ece9d531156da0d0ffb720ea52bbdbf87e347ff2d55c5e09e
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
