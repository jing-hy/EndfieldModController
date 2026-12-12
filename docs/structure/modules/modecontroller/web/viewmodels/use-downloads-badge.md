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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.030Z"
fingerprint: 232b847a66823520a1791a83a19dde2fa3c96461bf2985fe55ed35514d74d89d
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
