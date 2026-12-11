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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.367Z"
fingerprint: 452d0871f087e034aa0f40fee6f472b0b4281e65259e1df289f28d916a253084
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
