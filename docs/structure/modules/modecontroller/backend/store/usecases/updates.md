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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:50:17.056Z"
fingerprint: 18d144826b8d3822f9805f6299ac2b588aad233a0a0589dd90bf8fcfec438a49
source:
  - path: "endfieldmodcontroller/usecases/store/updates.py"
    line: 1
    end_line: 71
apis:
  - protocol: rpc
    path: "store.updates.parse_download_time"
    description:
      zh: >
          把 `download-info.json` 里的「下载时间」（本地时间字符串）转成时间戳。
      en: >
          Public entry parse_download_time of Store Update Verdict.
  - protocol: rpc
    path: "store.updates.compare_updates"
    description:
      zh: >
          把"库里已装的"与"远端索引"对上，判出**有更新 / 找不到 / 已最新**。
      en: >
          Public entry compare_updates of Store Update Verdict.
deps:
  - kind: reference
    to: modecontroller.backend.store.usecases.records
    label: {zh: "整数与路径解析", en: "Shared parsing"}
---
