---
uid: 5f0ab101
id: modecontroller.backend.store.interface.constants
parent: modecontroller.backend.store.interface
tags: [store, gamebanana]
name: {zh: "商城端点与实测上限", en: "Store Endpoints and Limits"}
description:
  zh: >
      香蕉网的端点、分页上限、TTL、字段版本号与字段白名单、NSFW 判据、图片分档与全局并发数 —— 全是实测出来的纯数据。改参数前先读模块头那三节。
      
  en: >
      GameBanana endpoints, page caps, TTLs, the schema version, the detail field whitelist, NSFW criteria, thumbnail tiers and the global image concurrency: pure measured data.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.982Z"
fingerprint: 887f66f4b3de695730579ff882d342caaa547b939cdccd47a9246b1a5b9ccbf1
source:
  - path: "endfieldmodcontroller/store/constants.py"
    line: 1
    end_line: 109
apis:
  - protocol: rpc
    path: "store.constants.BASE_URL"
    description:
      zh: >
          BASE_URL
          
      en: >
          BASE_URL
          
---
