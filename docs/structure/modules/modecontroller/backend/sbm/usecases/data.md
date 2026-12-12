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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.556Z"
fingerprint: 339065007fc35a4b3dcda1936b02cd406ceb54a5badd5e2fb48b0ca841caba92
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
