---
uid: 5f0ab105
id: modecontroller.backend.store.interface.images
parent: modecontroller.backend.store.interface
tags: [store, gamebanana]
name: {zh: "商城图片服务与闸门", en: "Store Image Service and Gate"}
description:
  zh: >
      本地只读图片服务 + 每线程长连接取图 + 全局 6 路并发闸门。一张失败不留半张图；服务起不来返回空，调用方回退 data URI。
      
  en: >
      Local read-only image server plus one long-lived connection per thread plus a process-wide six-slot gate. A failed image leaves nothing behind; no server means an empty base and a data-URI fallback.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.582Z"
fingerprint: f1e266941fc2f99a7119efa3a6d7fcfa50bfc4bc36c126d178b5f72847b0e02b
source:
  - path: "endfieldmodcontroller/store/images.py"
    line: 1
    end_line: 212
apis:
  - protocol: file
    path: "runtime/cache/modstore/thumbs/{sha1}.jpg"
    description:
      zh: >
          图片本地缓存（原样落盘）
          
      en: >
          Local image cache
          
deps:
  - kind: reference
    to: modecontroller.backend.store.interface.constants
    label: {zh: "并发上限", en: "Concurrency cap"}
  - kind: reference
    to: modecontroller.backend.store.interface.paths
    label: {zh: "缓存落点", en: "Cache location"}
  - kind: reference
    to: modecontroller.backend.store.interface.http
    label: {zh: "自报身份的 UA", en: "Identifying UA"}
---
