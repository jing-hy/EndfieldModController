---
uid: db7cfcb0
id: modecontroller.backend.baseline.usecases.status
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "状态与只读核对", en: "Status & Read-Only Preflight"}
description:
  zh: >
      一眼状态、诊断摘要、启动前只读核对三者同一口径；拿不到官方数据就是 official_unknown，任何调用方不得据此判通过。
      
  en: >
      一眼状态、诊断摘要、启动前只读核对三者同一口径；拿不到官方数据就是 official_unknown，任何调用方不得据此判通过。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.319Z"
fingerprint: 05acc83ea85d25a34581ce7d9d393ed90cb486b2a5d575725274b60fc101aa44
source:
  - path: "endfieldmodcontroller/usecases/baseline/status.py"
apis:
  - protocol: rpc
    path: "baseline.status"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.preflight"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.usecases.anchors
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.official
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.paths
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
