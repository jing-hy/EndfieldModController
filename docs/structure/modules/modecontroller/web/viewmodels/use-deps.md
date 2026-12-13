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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.040Z"
fingerprint: 9981133de4938ea79a539d378121b878b017b0fcb8769de89c03d6e39596117e
source:
  - path: "frontend/src/viewmodels/useDeps.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useDeps.useDeps"
    description:
      zh: >
          useDeps 的对外入口。
          
      en: >
          Public entry useDeps of Dependency flow.
          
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
