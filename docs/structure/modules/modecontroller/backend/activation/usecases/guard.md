---
uid: eb2a9b40
id: modecontroller.backend.activation.usecases.guard
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "Mod 库安全护栏", en: "Library Safety Guard"}
description:
  zh: >
      staging 与用户的 Mod 库任何形式重叠（相同/包含）就拒绝执行，一个文件都不动；清理前同样要过这道闸。
      
  en: >
      staging 与用户的 Mod 库任何形式重叠（相同/包含）就拒绝执行，一个文件都不动；清理前同样要过这道闸。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.310Z"
fingerprint: 3b737fd39ad11084651430f4110696d2d62cab344ce31e45460e5635a660b0c3
source:
  - path: "endfieldmodcontroller/usecases/activation/guard.py"
apis:
  - protocol: rpc
    path: "activation.guard.library_conflict"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "activation.guard.refuse_staging"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
