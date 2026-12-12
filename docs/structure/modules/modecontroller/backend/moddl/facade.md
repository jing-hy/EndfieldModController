---
uid: 98e9273c
id: modecontroller.backend.moddl.facade
parent: modecontroller.backend.moddl
tags: [refactor-v2]
name: {zh: "下载门面与组合根", en: "Download Facade"}
description:
  zh: >
      只做 re-export 与注入；20 个旧公开名按名保留（下载页队列与商城详情都在调）。
      
  en: >
      Re-exports and injection only; all 20 legacy public names are kept because the download queue and store details call them.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.773Z"
fingerprint: 468dbaa66eaf63a3838c444bda663bcfe3f18ff7586a78e070c626409a87e042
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
