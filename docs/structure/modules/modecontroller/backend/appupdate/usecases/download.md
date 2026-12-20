---
uid: f2e0c134
id: modecontroller.backend.appupdate.usecases.download
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "下载编排", en: "Download Orchestration"}
description:
  zh: >
      下载后独立复核（哈希不符就删；无哈希至少要是 PE；体积下限）。
      
  en: >
      Re-verify after download.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 18faf941784ab25b541deb76c6e96d802d336c0315d4c083100d4949b3014ac3
source:
  - path: "endfieldmodcontroller/usecases/appupdate/download.py"
    line: 1
    end_line: 90
apis:
  - protocol: rpc
    path: "appupdate.download.download_update"
    description:
      zh: >
          下载更新包。
          
      en: >
          Download the update payload.
          
---
