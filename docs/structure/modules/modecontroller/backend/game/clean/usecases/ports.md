---
uid: c7a1d011
id: modecontroller.backend.game.clean.usecases.ports
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      净化要外部提供哪五类事实：文件与清单、游戏目录与注入判定、原版基线、进程、版本形态。只写形状，不写实现；日志出口仍是调用方传进来的回调（不做端口）。
      
  en: >
      The five facts cleaning needs from outside: files and manifests, game folder and injection judgement, original baseline, processes, edition. Shapes only; the log sink stays the caller's callback.
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.005Z"
fingerprint: 0952b631d03df1f2f279a1673e6ce6a24717ff0153dcf6a3f01d29048e44297f
source:
  - path: "endfieldmodcontroller/usecases/gameclean/ports.py"
    line: 1
    end_line: 173
apis: []
---
