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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.908Z"
fingerprint: 16df606333b03d162cf18bb0ff28bb524b6f629db69fae84fc1138161fabf2ea
source:
  - path: "endfieldmodcontroller/usecases/appupdate/download.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.download.download_update"
    description:
      zh: >
          下载更新包。
          
      en: >
          Download the update payload.
          
---
