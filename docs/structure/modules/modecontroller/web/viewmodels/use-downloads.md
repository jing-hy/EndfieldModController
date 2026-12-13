---
uid: 8f70a656
id: modecontroller.web.viewmodels.use-downloads
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "下载页编排", en: "Downloads flow"}
description:
  zh: >
      1 秒轮询快照、控制动作串行、三类任务卡与弹窗。
      
  en: >
      Snapshot polling, serialised controls.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.041Z"
fingerprint: 1194ceac7d0a4278d3b9b971a8ce764d4877990a2ce40eddea644a6e085168c8
source:
  - path: "frontend/src/viewmodels/useDownloads.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useDownloads.POLL_INTERVAL_MS"
    description:
      zh: >
          POLL_INTERVAL_MS 的对外入口。
          
      en: >
          Public entry POLL_INTERVAL_MS of Downloads flow.
          
  - protocol: rpc
    path: "viewmodels.useDownloads.useDownloads"
    description:
      zh: >
          useDownloads 的对外入口。
          
      en: >
          Public entry useDownloads of Downloads flow.
          
deps:
  - kind: call
    to: modecontroller.web.domain.downloads
    label: {zh: "调判断与口径", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
