---
uid: 44a25467
id: modecontroller.backend.baseline.usecases.capture
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "采集与刷新", en: "Capture & Refresh"}
description:
  zh: >
      把游戏目录那份原样复制进基线并记 size/sha256/mtime；刷新前把旧的整份移到 _prev（只留最近一份）。
      
  en: >
      把游戏目录那份原样复制进基线并记 size/sha256/mtime；刷新前把旧的整份移到 _prev（只留最近一份）。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.470Z"
fingerprint: 6e091cf0b9b6b262d4379d25c9e64a211b931596bccfa54494a3cb3cecf13e04
source:
  - path: "endfieldmodcontroller/usecases/baseline/capture.py"
apis:
  - protocol: rpc
    path: "baseline.capture"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.purge_legacy_backup"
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
