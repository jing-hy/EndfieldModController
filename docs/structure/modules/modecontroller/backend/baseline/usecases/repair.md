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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: fb720ce2654d57d00f6c675c4c188df4120b388a2cb90cd0476535d8a15e4316
source:
  - path: "endfieldmodcontroller/usecases/baseline/repair.py"
    line: 1
    end_line: 353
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
