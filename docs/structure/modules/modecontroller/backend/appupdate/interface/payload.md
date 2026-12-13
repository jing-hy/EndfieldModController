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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.906Z"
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
