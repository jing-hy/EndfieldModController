---
uid: ade962f6
id: modecontroller.backend.appupdate.usecases.check
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "检查更新", en: "Update Check"}
description:
  zh: >
      缓存命中与有效期、按通道隔离缓存、写缓存。
      
  en: >
      Cache hit and TTL, per-channel isolation and writing the cache.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.609Z"
fingerprint: dbf6a886c28c75589bbe9cfebfebbffd30b7dedd1d3a3b42dc66a3eb4895630c
source:
  - path: "endfieldmodcontroller/usecases/appupdate/check.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.check.check_update"
    description:
      zh: >
          检查更新。
          
      en: >
          Check for updates.
          
---
