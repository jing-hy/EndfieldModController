---
uid: b4000003
id: modecontroller.web.viewmodels.use-downloads-badge
parent: modecontroller.web.viewmodels
tags: [frontend, viewmodel]
name: {zh: "下载徽标轮询", en: "Downloads Badge VM"}
description:
  zh: >
      2 秒问一次轻量接口；失败静默、没有端口就跳过。
      
  en: >
      Polls the lightweight download counter.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.040Z"
fingerprint: 2dbfe2909e5187a7f2f82e05933b39cc3b1119ab6439f1aeeddac25b25cf0f90
source:
  - path: "frontend/src/viewmodels/useDownloadsBadge.ts"
apis:
  - protocol: rpc
    path: "viewmodels.useDownloadsBadge.POLL_INTERVAL_MS"
    description:
      zh: >
          POLL_INTERVAL_MS 的对外入口。
          
      en: >
          Public entry POLL_INTERVAL_MS of Downloads Badge VM.
          
  - protocol: rpc
    path: "viewmodels.useDownloadsBadge.useDownloadsBadge"
    description:
      zh: >
          useDownloadsBadge 的对外入口。
          
      en: >
          Public entry useDownloadsBadge of Downloads Badge VM.
          
---
