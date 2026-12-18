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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.285Z"
fingerprint: fcc7c6cc9de271c022a695e1264a44d16764891316986ef6fc68014bc1b81d83
source:
  - path: "endfieldmodcontroller/usecases/eff/toggle.py"
    line: 1
apis:
  - protocol: rpc
    path: "eff.toggle.set_enabled"
    description:
      zh: >
          切换 EFF 启停
          
      en: >
          Toggle EFF enabled state
          
---
