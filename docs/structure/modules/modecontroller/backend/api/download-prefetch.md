---
uid: bb60d4c0
id: modecontroller.backend.api.download-prefetch
parent: modecontroller.backend.api
tags: [api, download, gamebanana]
name: {zh: "香蕉网元信息预取", en: "GameBanana Prefetch"}
description:
  zh: >
      从 download.py 拆出的香蕉网下载辅助模块：入队即后台预取元信息与封面，续传导致临时封面丢失时按 page 补拉。
      
  en: >
      Helper split from download.py: prefetches GameBanana metadata and covers immediately on enqueue, and re-fetches missing covers on resume.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:56:49.701Z"
fingerprint: 0b64eb058de162495142c49f4e11777a1f2f06c8f940edc062bd37fcd53ec3bb
source:
  - path: "endfieldmodcontroller/api/mixins/download_prefetch.py"
    line: 1
    end_line: 141
apis: []
---
