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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.754Z"
fingerprint: 8aeba64f11610b4aaae8e6a1a415a6a57b33fb9704d406cad121955eb163b2f0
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
