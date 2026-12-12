---
uid: 3e9d3013
id: modecontroller.backend.sbm.usecases.pack
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "工具包导入", en: "Tool Pack Import"}
description:
  zh: >
      用新发布包更新工具本体：保留日志/预设/数据/settings，并把版本号写进 version.txt。
      
  en: >
      Update the tool itself from a release pack: keep logs, presets, data and settings, and record the version into version.txt.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.687Z"
fingerprint: 0c155e010cce69fa12ddfc33dbb5864154bce7944df9652290f37cd9afc53625
source:
  - path: "endfieldmodcontroller/usecases/sbm/pack.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.pack.import_pack"
    description:
      zh: >
          导入工具包。
          
      en: >
          Import a tool pack.
          
---
