---
uid: 860be90a
id: modecontroller.backend.eff.usecases.toggle
parent: modecontroller.backend.eff.usecases
tags: [eff-integration]
name: {zh: "EFF 启停用例", en: "EFF Toggle Usecase"}
description:
  zh: >
      通过重命名 plugin/eff.dll 可逆启停 EFF，不动配置与 Mod。
      
  en: >
      Reversibly toggle EFF via renaming plugin/eff.dll without touching config or mods.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: eda8ddc3ec1cb3e06dd715e4c5e953beeb03793f62d666fa7bbb192694bc9156
source:
  - path: "endfieldmodcontroller/usecases/eff/toggle.py"
    line: 1
    end_line: 59
apis:
  - protocol: rpc
    path: "eff.toggle.set_enabled"
    description:
      zh: >
          切换 EFF 启停
          
      en: >
          Toggle EFF enabled state
          
---
