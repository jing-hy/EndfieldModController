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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.456Z"
fingerprint: 856d9b8e1dbb27974c3d6cc27094b0e9f0a135d4127fa699d9e9bb0e633efdbd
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
