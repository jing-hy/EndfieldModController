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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 61c00fded9d2da0f0d90bab62c102930fc0e0b5bc2b34c65713224656043b3bc
source:
  - path: "frontend/src/domain/downloads.ts"
    line: 1
    end_line: 409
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
