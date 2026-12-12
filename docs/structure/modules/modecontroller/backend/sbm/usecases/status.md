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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.572Z"
fingerprint: c0bb1250a3124a96b7af0d451a9043ba7d195607038ac94ff247464db1aeb334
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
