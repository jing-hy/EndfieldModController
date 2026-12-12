---
uid: d38514c6
id: modecontroller.backend.activation.usecases.dependency
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "依赖规划与去重", en: "Dependency Planning"}
description:
  zh: >
      为每个需要的依赖挑唯一一份（内部优先），记下屏蔽了哪些与为什么，并翻译成给人看的日志。
      
  en: >
      为每个需要的依赖挑唯一一份（内部优先），记下屏蔽了哪些与为什么，并翻译成给人看的日志。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.602Z"
fingerprint: 2ead32e2a26d1100d1931dee7ead06a5f44bfa6b42578ee9605ac00d73aa3ffc
source:
  - path: "endfieldmodcontroller/usecases/activation/dependency.py"
apis:
  - protocol: rpc
    path: "plan_dependencies"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "dependency_note"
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
