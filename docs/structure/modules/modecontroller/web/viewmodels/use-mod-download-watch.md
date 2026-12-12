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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.646Z"
fingerprint: dd9ef344389d2d7f121f3d8dd7afc5b1930a7faae9a19d91778fd9bb824493f9
source:
  - path: "frontend/src/viewmodels/useModDownloadWatch.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "轮询下载快照", en: "Polls downloads"}
---
