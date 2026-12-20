---
uid: ecfb903f
id: modecontroller.backend.appupdate.usecases.peek
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "只读窥视", en: "Read-only Peek"}
description:
  zh: >
      首屏只读磁盘缓存，绝不联网。
      
  en: >
      First-screen peek reads only the disk cache.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: a10fe18ebd64bf120baba12e76891f1a5911db3099eb7763a8b5f10778b466a7
source:
  - path: "endfieldmodcontroller/usecases/appupdate/peek.py"
    line: 1
    end_line: 48
apis:
  - protocol: rpc
    path: "appupdate.peek.peek_cache"
    description:
      zh: >
          只读缓存。
          
      en: >
          Read the cache only.
          
---
