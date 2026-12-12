---
uid: 38c7c8bf
id: modecontroller.backend.sbm.usecases.version
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "版本解析", en: "Version Parsing"}
description:
  zh: >
      目录名 / version.txt / 工具包版本三条来源的优先级。
      
  en: >
      Priority among folder name, version.txt and tool-pack version.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.687Z"
fingerprint: ca7788b8ad28a4ba345cda8641f21961f6b11e695dbcbb337efbca4797df059d
source:
  - path: "endfieldmodcontroller/usecases/sbm/version.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.version.version_from_name"
    description:
      zh: >
          从名字里抠版本号。
          
      en: >
          Extract a version from a name.
          
  - protocol: rpc
    path: "sbm.version.tool_version"
    description:
      zh: >
          工具版本。
          
      en: >
          Tool version.
          
---
