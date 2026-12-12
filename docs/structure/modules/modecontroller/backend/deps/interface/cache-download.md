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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.634Z"
fingerprint: 264bb5164551d061e45d911d860984c428484926fd590e2aca6486f1d614be07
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
