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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.953Z"
fingerprint: 8e8bc2f026a3017f793b3e6bf11d6b91a4f92e9e3a52014a4904fda778a746e2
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
