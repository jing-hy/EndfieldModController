---
uid: 764ac053
id: modecontroller.backend.library.usecases.models
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "数据记录", en: "Models"}
description:
  zh: >
      Action、ModInfo、PatchRecord 等纯数据记录。
      
  en: >
      Action、ModInfo、PatchRecord 等纯数据记录。
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.864Z"
fingerprint: e922294559a491a3f1a481a57f7aa099fff369a7a0a5111b71d95ab577b16a7b
source:
  - path: "endfieldmodcontroller/usecases/library/models.py"
    line: 1
    end_line: 142
apis:
  - protocol: rpc
    path: "Action"
    description:
      zh: >
          对外接口 Action
          
      en: >
          Public entry Action
          
  - protocol: rpc
    path: "ModInfo"
    description:
      zh: >
          对外接口 ModInfo
          
      en: >
          Public entry ModInfo
          
  - protocol: rpc
    path: "PatchRecord"
    description:
      zh: >
          对外接口 PatchRecord
          
      en: >
          Public entry PatchRecord
          
deps:
  - kind: call
    to: modecontroller.backend.library.usecases.classify
    label: {zh: "同层用例", en: "sibling use case"}
---
