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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.617Z"
fingerprint: f6665792b886f63c2d737dd9019fa18663b6725ad4e476450bb15adc3d3e3e1b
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
