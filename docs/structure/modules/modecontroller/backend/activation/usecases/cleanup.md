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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.478Z"
fingerprint: bca99928766d658bd36aa3b76b5b9982b386f92ebdd77ca9a0f2bc6882b5e80f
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
