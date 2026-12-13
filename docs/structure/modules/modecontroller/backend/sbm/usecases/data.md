---
uid: 063179a5
id: modecontroller.backend.sbm.usecases.data
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "插件数据补齐", en: "Plugin Data"}
description:
  zh: >
      角色数据、预设、运行时配置；管理器模板实例化成实体文件；管理器 settings 预写游戏目录。
      
  en: >
      Character data, presets and runtime config; instantiate manager templates; pre-seed the manager settings with the game folder.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.972Z"
fingerprint: 7bce02f842b5c368149875925ed8780aced26f0c8b7677db46f03a7427706aaa
source:
  - path: "endfieldmodcontroller/usecases/sbm/data.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.data.ensure_all"
    description:
      zh: >
          幂等补齐插件数据。
          
      en: >
          Idempotently ensure plugin data.
          
---
