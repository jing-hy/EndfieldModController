---
uid: 6138d32e
id: modecontroller.backend.sbm.usecases.manager
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "管理器启动", en: "Manager Launch"}
description:
  zh: >
      先补数据再打开管理器（否则会被要求重新选游戏目录）。
      
  en: >
      Ensure data before opening the manager, otherwise it asks for the game folder again.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.571Z"
fingerprint: eb4a90908f2e4d389add0d8fcd40856c724d091a635164e99780623839ffaa81
source:
  - path: "endfieldmodcontroller/usecases/sbm/manager.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.manager.open_manager"
    description:
      zh: >
          打开管理器。
          
      en: >
          Open the manager.
          
---
