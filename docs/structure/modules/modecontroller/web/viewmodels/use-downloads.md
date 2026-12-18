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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:42:32.045Z"
fingerprint: 2580450a05d5695571f5ed32993c34a098d5135dd6c2bafd6218f747ae0c5cd3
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
