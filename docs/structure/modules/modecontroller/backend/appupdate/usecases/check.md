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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 848810012c1637e90809456e6e9d602fd707cd4b1222ece05c64a3d6c1c21a3c
source:
  - path: "endfieldmodcontroller/usecases/appupdate/check.py"
    line: 1
    end_line: 163
apis:
  - protocol: rpc
    path: "appupdate.check.check_update"
    description:
      zh: >
          检查更新。
          
      en: >
          Check for updates.
          
---
