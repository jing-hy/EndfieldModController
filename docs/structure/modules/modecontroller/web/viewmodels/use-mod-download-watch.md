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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.032Z"
fingerprint: dd9ef344389d2d7f121f3d8dd7afc5b1930a7faae9a19d91778fd9bb824493f9
source:
  - path: "frontend/src/viewmodels/useModDownloadWatch.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useModDownloadWatch.useModDownloadWatch"
    description:
      zh: >
          useModDownloadWatch 的对外入口。
          
      en: >
          Public entry useModDownloadWatch of Download watchers.
          
deps:
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "轮询下载快照", en: "Polls downloads"}
---
