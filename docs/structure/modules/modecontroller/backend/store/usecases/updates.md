---
uid: 5f0ab209
id: modecontroller.backend.store.usecases.updates
parent: modecontroller.backend.store.usecases
tags: [store, gamebanana]
name: {zh: "商城更新判定", en: "Store Update Verdict"}
description:
  zh: >
      把本地「下载时间」解析成时间戳，与远端索引比出有更新 / 已最新 / 远端找不到；没有 source_id 的一律不猜。
      
  en: >
      Parses the local download time and compares it with the remote index into updated / current / missing; entries without a source_id are never guessed.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.570Z"
fingerprint: 18d144826b8d3822f9805f6299ac2b588aad233a0a0589dd90bf8fcfec438a49
source:
  - path: "endfieldmodcontroller/usecases/store/updates.py"
    line: 1
    end_line: 71
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.store.usecases.records
    label: {zh: "整数与路径解析", en: "Shared parsing"}
---
