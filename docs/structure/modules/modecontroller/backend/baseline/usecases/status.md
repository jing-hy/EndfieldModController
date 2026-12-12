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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.471Z"
fingerprint: 9054d057f6801155bc46a7722cedd61892699b1010425c70207f41bc45d903ca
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
