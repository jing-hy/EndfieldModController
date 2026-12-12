---
uid: 79437c36
id: modecontroller.backend.deps.interface.http
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "网络原语", en: "HTTP Primitives"}
description:
  zh: >
      内存下载与落盘下载（一律走多线下载器）+ 哈希校验 + JSON 查询。
      
  en: >
      In-memory and on-disk downloads through the multi-line engine with hash verification, plus JSON lookups.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.634Z"
fingerprint: 058b37e931088939876d15c0f5a6e52decea22c55a866f211cfdbd33ef921fdf
source:
  - path: "endfieldmodcontroller/deps/http.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.http.http_get"
    description:
      zh: >
          取内容或落盘。
          
      en: >
          Fetch content or write to disk.
          
---
