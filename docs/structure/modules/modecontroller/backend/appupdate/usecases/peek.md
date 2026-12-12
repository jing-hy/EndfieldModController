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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.468Z"
fingerprint: b1ab62c568d5e8f7af0dc0cb9cdd03270561cdf60a114c4e7bcf3364ff438439
source:
  - path: "endfieldmodcontroller/usecases/appupdate/peek.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.peek.peek_cache"
    description:
      zh: >
          只读缓存。
          
      en: >
          Read the cache only.
          
---
