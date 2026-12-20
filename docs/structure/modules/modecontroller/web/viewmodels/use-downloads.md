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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: aa9397278978017f8631e0468b7bd671a2e246626592d125d558ce52cf97cffe
source:
  - path: "frontend/src/viewmodels/useDownloads.ts"
    line: 1
    end_line: 597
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
