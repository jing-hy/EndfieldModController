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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.479Z"
fingerprint: a772b4eaef3fc130909d6e0c394412d92f70542ba7941ac7989318e8bfd0cde1
source:
  - path: "frontend/src/viewmodels/useDownloads.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.downloads
    label: {zh: "调判断与口径", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
