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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.848Z"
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
