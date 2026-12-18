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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.615Z"
fingerprint: 73d91b79b3c6fe52644e7f8cf5d6c444edcb9434b7d671cc83722fd1e6142e2d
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
