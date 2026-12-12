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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.567Z"
fingerprint: 819d650a6f17358a2e61d63446b8bf8073ad18626bacea9c160222c0054fcd5b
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
