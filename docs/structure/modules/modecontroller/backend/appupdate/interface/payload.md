---
uid: dedc0596
id: modecontroller.backend.appupdate.interface.payload
parent: modecontroller.backend.appupdate.interface
tags: [refactor-v2]
name: {zh: "载荷检查", en: "Payload Checks"}
description:
  zh: >
      PE 头检查、sha256、从 zip 里解出 exe。
      
  en: >
      PE header check, sha256 and extracting the exe from a zip.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.465Z"
fingerprint: c21d42ca457e489f5ee7bd81522a3b059e885a7634c553998d2331fa2b29b567
source:
  - path: "endfieldmodcontroller/appupdate/payload.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.payload.sha256"
    description:
      zh: >
          文件哈希。
          
      en: >
          File hash.
          
---
