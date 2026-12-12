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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.456Z"
fingerprint: adca0c2f8e1d29d1b2c3f4103037876b5a29b33f06bf4b06528a308603ea08f5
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
