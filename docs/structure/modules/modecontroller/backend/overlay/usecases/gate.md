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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T16:11:48.794Z"
fingerprint: 0e3efac57478766604055933d304858c1f4e79b2b3131c1026ce9ed3cbddd29f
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
