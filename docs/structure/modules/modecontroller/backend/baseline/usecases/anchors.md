---
uid: 3ef73fc4
id: modecontroller.backend.baseline.usecases.anchors
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "版本锚点", en: "Version Anchors"}
description:
  zh: >
      读 game_files / verify_files 的 size + md5 作为“游戏版本变没变”的锚点，不存在记 absent。
      
  en: >
      读 game_files / verify_files 的 size + md5 作为“游戏版本变没变”的锚点，不存在记 absent。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.613Z"
fingerprint: ce3846e505770119915dc61d23ad49ad80d7e8210f6df15c42b6b7edbe76e703
source:
  - path: "endfieldmodcontroller/usecases/baseline/anchors.py"
apis:
  - protocol: rpc
    path: "baseline.anchors"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
