---
uid: d818fd5a
id: modecontroller.backend.activation.usecases.cleanup
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "只清自己的产物", en: "Own-Outputs Cleanup"}
description:
  zh: >
      清理时只删 MC_ 前缀或 active_targets 记录过的产物，其余一律保留并如实列出；空选集走另一条分支。
      
  en: >
      清理时只删 MC_ 前缀或 active_targets 记录过的产物，其余一律保留并如实列出；空选集走另一条分支。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.749Z"
fingerprint: 87e6f12e42403b08690314885c684e85f4b9ca957d390bbb0b22a09a0d7dad76
source:
  - path: "endfieldmodcontroller/usecases/activation/cleanup.py"
apis:
  - protocol: rpc
    path: "cleanup_staging"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "activation.empty_selection"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.guard
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.models
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
