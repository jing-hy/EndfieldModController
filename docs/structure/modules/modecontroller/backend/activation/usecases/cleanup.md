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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 20065f7858c7e8df9f82aa28f0f86687a932f851815740cdc62fda8a716fcadd
source:
  - path: "endfieldmodcontroller/usecases/activation/cleanup.py"
    line: 1
    end_line: 167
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
