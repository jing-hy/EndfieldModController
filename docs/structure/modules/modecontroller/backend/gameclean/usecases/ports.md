---
uid: c7a1d011
id: modecontroller.backend.gameclean.usecases.ports
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      净化要外部提供哪五类事实：文件与清单、游戏目录与注入判定、原版基线、进程、版本形态。只写形状，不写实现；日志出口仍是调用方传进来的回调（不做端口）。
      
  en: >
      The five facts cleaning needs from outside: files and manifests, game folder and injection judgement, original baseline, processes, edition. Shapes only; the log sink stays the caller's callback.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.944Z"
fingerprint: b7776bddb4a9e2788cf31953fc2dc27ed38a872b125b4fb1ecdcdb1c630fc6c4
source:
  - path: "endfieldmodcontroller/usecases/gameclean/ports.py"
    line: 1
    end_line: 173
apis:
  - protocol: rpc
    path: "game.ports.Files"
    description:
      zh: >
          Files
          
      en: >
          Files
          
---
