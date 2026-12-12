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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:34.310Z"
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
