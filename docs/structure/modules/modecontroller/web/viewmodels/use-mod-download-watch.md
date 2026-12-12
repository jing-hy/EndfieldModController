---
uid: dfa95df6
id: modecontroller.web.viewmodels.use-mod-download-watch
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "Mod 下载边沿提醒", en: "Download watchers"}
description:
  zh: >
      下载完/暂停/失败/需手动解压的边沿提醒，不碰界面。
      
  en: >
      Edge notifications for download states.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.791Z"
fingerprint: b0b8edb801fdb197239094ad0368b9a2f0e7664eb106ce4c79a03703bef1b489
source:
  - path: "frontend/src/viewmodels/useModDownloadWatch.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "轮询下载快照", en: "Polls downloads"}
---
