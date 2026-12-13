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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.967Z"
fingerprint: 4b77fe48e557d65e2c26bd5fff4831b35d6ccf9a84af320fe80f9b294c228bf9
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
