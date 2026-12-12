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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.492Z"
fingerprint: 2590e838382ec1867eb88b8233f768626917efe0782383e5db0784f721f0c29c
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
