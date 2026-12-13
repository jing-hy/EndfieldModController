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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.973Z"
fingerprint: 29863a53b7641f83af0f34d4e96fde2d1a0c5d6d34ff6e36067a0afb81a0d945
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
