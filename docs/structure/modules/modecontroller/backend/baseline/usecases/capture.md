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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.614Z"
fingerprint: 22a3be41dce2f073d84d99c83b7067563bd653c618c08aae8c101c641b8b8612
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
