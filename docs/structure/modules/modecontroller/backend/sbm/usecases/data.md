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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.686Z"
fingerprint: 46ea84cd0c4e836a6e05e4a38d611a05c8407016b465dd7e20e04a55eb6ceedf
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
