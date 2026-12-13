---
uid: cdbc41f7
id: modecontroller.backend.sbm.usecases.status
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "状态与判据", en: "Status and Verdicts"}
description:
  zh: >
      工具/DLL/数据就绪/插件自报状态/本次注入结果；模式只剩一种（直接注入）。
      
  en: >
      Tool, DLL, data readiness, plugin self-reported state and this session's injection result; only one mode remains (direct injection).
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.974Z"
fingerprint: 3becc72de1da9515bdac0a0e087e10816fb184b986e9d604c9171f06c2cd3cd6
source:
  - path: "endfieldmodcontroller/usecases/sbm/status.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.status.build"
    description:
      zh: >
          状态快照。
          
      en: >
          Status snapshot.
          
  - protocol: rpc
    path: "sbm.status.other_plugin_dlls"
    description:
      zh: >
          plugin 下还有哪些别的插件。
          
      en: >
          Which other plugins live under plugin.
          
---
