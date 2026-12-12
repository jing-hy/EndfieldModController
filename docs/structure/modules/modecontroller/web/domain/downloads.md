---
uid: 1ea4cde5
id: modecontroller.web.domain.downloads
parent: modecontroller.web.domain
tags: [frontend]
name: {zh: "下载页判断", en: "Downloads judgement"}
description:
  zh: >
      队列分区、进度与速度口径、停滞判定、官方修复文案（纯函数）。
      
  en: >
      Queue sections, progress wording, stall rules.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.986Z"
fingerprint: 3647bb73ea07dea08b34eacbf8826becf7af4c85605c0966dc6ca4a585100514
source:
  - path: "frontend/src/domain/downloads.ts"
apis:
  - protocol: rpc
    path: "domain.downloads.DONE_STATUS"
    description:
      zh: >
          DONE_STATUS 的对外入口。
          
      en: >
          Public entry DONE_STATUS of Downloads judgement.
          
  - protocol: rpc
    path: "domain.downloads.ACTIVE_STATUSES"
    description:
      zh: >
          ACTIVE_STATUSES 的对外入口。
          
      en: >
          Public entry ACTIVE_STATUSES of Downloads judgement.
          
  - protocol: rpc
    path: "domain.downloads.DOWNLOADING_STATUS"
    description:
      zh: >
          DOWNLOADING_STATUS 的对外入口。
          
      en: >
          Public entry DOWNLOADING_STATUS of Downloads judgement.
          
  - protocol: rpc
    path: "domain.downloads.itemTone"
    description:
      zh: >
          itemTone 的对外入口。
          
      en: >
          Public entry itemTone of Downloads judgement.
          
  - protocol: rpc
    path: "domain.downloads.isActiveStatus"
    description:
      zh: >
          isActiveStatus 的对外入口。
          
      en: >
          Public entry isActiveStatus of Downloads judgement.
          
  - protocol: rpc
    path: "domain.downloads.showsSpeed"
    description:
      zh: >
          showsSpeed 的对外入口。
          
      en: >
          Public entry showsSpeed of Downloads judgement.
          
---
