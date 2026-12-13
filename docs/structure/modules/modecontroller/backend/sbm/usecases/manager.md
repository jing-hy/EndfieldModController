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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.973Z"
fingerprint: f5c433343e9a17bceca83eef33f832131eb2cd7522a71b397bef96a93dd3abcb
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
