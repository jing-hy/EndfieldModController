---
uid: 5aaf78f6
id: modecontroller.backend.baseline.usecases.repair
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "修复计划与落位", en: "Repair Plan & Restore"}
description:
  zh: >
      核对游戏目录与官方后产出可执行修复计划（先只读），以及单模块还原与官方单文件下载（临时文件校验通过再原子替换）。
      
  en: >
      核对游戏目录与官方后产出可执行修复计划（先只读），以及单模块还原与官方单文件下载（临时文件校验通过再原子替换）。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.471Z"
fingerprint: ee63854fdec93cdfa259ce0413853ce82a4d39d6c5ef74b7e3a8c8e4b88fbc24
source:
  - path: "endfieldmodcontroller/usecases/baseline/repair.py"
apis:
  - protocol: rpc
    path: "baseline.plan_repair"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.restore_module"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.download_official_file"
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
    to: modecontroller.backend.baseline.usecases.candidates
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.usecases.capture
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
