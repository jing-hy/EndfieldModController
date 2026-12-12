---
uid: effa65c7
id: modecontroller.backend.activation.usecases.active-set
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "激活集解析", en: "Active-Set Resolution"}
description:
  zh: >
      定出最终真正会加载的那一套：筛出非依赖候选、同角色互斥（开关关了就都留）、依赖只在被引用时激活，产出完整报告。
      
  en: >
      定出最终真正会加载的那一套：筛出非依赖候选、同角色互斥（开关关了就都留）、依赖只在被引用时激活，产出完整报告。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.478Z"
fingerprint: 5fd0d96897a6c935aa6d37cac479308b3b5d126a2a9bddb50e2e789bdb8b8a63
source:
  - path: "endfieldmodcontroller/usecases/activation/active_set.py"
apis:
  - protocol: rpc
    path: "resolve_active_set"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.dependency
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.models
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
