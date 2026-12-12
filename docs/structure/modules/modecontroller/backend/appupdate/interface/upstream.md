---
uid: ee31f61d
id: modecontroller.backend.appupdate.interface.upstream
parent: modecontroller.backend.appupdate.interface
tags: [refactor-v2]
name: {zh: "上游查询", en: "Upstream Lookups"}
description:
  zh: >
      网页优先 + API 补全；两条路线版本不一致时只用版本号，不补体积与哈希。
      
  en: >
      Web first with API enrichment; on disagreement only the version is used.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.489Z"
fingerprint: a81b9d5c2752676ad366e3a8d63f02da21864e8cc264a088fdbccaa496872fe5
source:
  - path: "endfieldmodcontroller/appupdate/upstream.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.upstream.latest_release"
    description:
      zh: >
          正式版路线。
          
      en: >
          Latest stable release.
          
  - protocol: rpc
    path: "appupdate.upstream.enrich_with_api"
    description:
      zh: >
          用 API 补全体积与哈希。
          
      en: >
          Enrich size and digest from the API.
          
---
