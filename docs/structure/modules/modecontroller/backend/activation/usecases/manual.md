---
uid: 3f227e63
id: modecontroller.backend.activation.usecases.manual
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "手动 Mod 收编", en: "Manual Mod Adoption"}
description:
  zh: >
      发现用户手动放进 staging 的 Mod、按命名空间识别同一个 Mod、把它们同步进 Mod 库并标记为已开启。
      
  en: >
      发现用户手动放进 staging 的 Mod、按命名空间识别同一个 Mod、把它们同步进 Mod 库并标记为已开启。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.310Z"
fingerprint: f56a2f353d84ff73eae1064c3f2649a7a65d235b558e6df2a0326397c43db48c
source:
  - path: "endfieldmodcontroller/usecases/activation/manual.py"
apis:
  - protocol: rpc
    path: "activation.find_manual_mods"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "activation.import_manual_mods"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.models
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
