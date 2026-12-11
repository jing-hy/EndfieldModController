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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.507Z"
fingerprint: 8f733a767b519703538a4c7eb6ee5748db3fbc8603e9d060329cc9fbc0ea2f80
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
