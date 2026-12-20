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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: d0395e7f860c93f2ba66419296d363c46a52470f9e8afe54179c61721df2741d
source:
  - path: "frontend/src/viewmodels/useModDownloadWatch.ts"
    line: 1
    end_line: 199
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
