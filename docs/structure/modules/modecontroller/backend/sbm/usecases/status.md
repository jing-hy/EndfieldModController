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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 03973d272767f5e0f4a16cc729d2456edcca5a7a9dc9b9a2594c7f6eea25a289
source:
  - path: "endfieldmodcontroller/usecases/sbm/status.py"
    line: 1
    end_line: 172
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
