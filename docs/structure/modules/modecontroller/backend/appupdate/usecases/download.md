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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.467Z"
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
