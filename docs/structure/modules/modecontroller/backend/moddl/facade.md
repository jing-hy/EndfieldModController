---
uid: 98e9273c
id: modecontroller.backend.moddl.facade
parent: modecontroller.backend.moddl
state: planned
tags: [refactor-v2]
name: {zh: "下载门面与组合根", en: "Download Facade"}
description:
  zh: >
      只做 re-export 与注入；20 个旧公开名按名保留（下载页队列与商城详情都在调）。
      
  en: >
      Re-exports and injection only; all 20 legacy public names are kept because the download queue and store details call them.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/moddl.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.facade.download"
    description:
      zh: >
          下载一个链接。
          
      en: >
          Download one URL.
          
  - protocol: rpc
    path: "moddl.facade.parse_urls"
    description:
      zh: >
          清洗并去重地址。
          
      en: >
          Clean and dedupe URLs.
          
  - protocol: rpc
    path: "moddl.facade.summarize"
    description:
      zh: >
          任务计数。
          
      en: >
          Count tasks.
          
---
