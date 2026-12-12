---
uid: b4ddb4b2
id: modecontroller.backend.deps.interface.cache-download
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "带缓存的下载", en: "Cached Download"}
description:
  zh: >
      同 URL 命中复用，命中也要按哈希复核；不命中才真下。
      
  en: >
      Reuse a cached file for the same URL, re-verify its hash even on a hit, and only download on a miss.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.511Z"
fingerprint: 7e5b1429a69bd806d5b0ca540eaeac1e2b545e59f8045a5e352850e2b9751e2c
source:
  - path: "endfieldmodcontroller/deps/cache_download.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.cache-download.download"
    description:
      zh: >
          带缓存的下载。
          
      en: >
          Cached download.
          
---
