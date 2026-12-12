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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.687Z"
fingerprint: d45fa80c1a698f2ecead876f3324c8e19243c7ec6397798d23ae7fae2fa404d7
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
