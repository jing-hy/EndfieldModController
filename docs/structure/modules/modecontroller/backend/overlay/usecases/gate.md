---
uid: f0d58fb8
id: modecontroller.backend.overlay.usecases.gate
parent: modecontroller.backend.overlay.usecases
tags: [overlay, gate]
name: {zh: "显隐门禁", en: "Show Gate"}
description:
  zh: >
      面板到底该不该出现：游戏连续运行够久且本次启动期间见过注入证据才算；两条证据都按“本次启动期间见过即算”，避免 XXMI 先退出就再也判不出来。
      
  en: >
      面板到底该不该出现：游戏连续运行够久且本次启动期间见过注入证据才算；两条证据都按“本次启动期间见过即算”，避免 XXMI 先退出就再也判不出来。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.564Z"
fingerprint: abb3c74133be63cb6f4e346c8e4ba6de62ee9625527df233338e31f3a604debf
source:
  - path: "endfieldmodcontroller/usecases/overlay/gate.py"
apis:
  - protocol: rpc
    path: "overlay.gate.evaluate_overlay_gate"
    description:
      zh: >
          面板该不该出现
          
      en: >
          Whether the panel may appear
          
  - protocol: rpc
    path: "overlay.gate.overlay_ready"
    description:
      zh: >
          游戏是否运行够久
          
      en: >
          Whether the game has run long enough
          
---
