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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.733Z"
fingerprint: d3652a852e848160b51a5a3771b3934596821a24855639b953e03dc0459a5558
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
