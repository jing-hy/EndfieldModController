---
uid: 8a4de56d
id: modecontroller.backend.baseline.usecases.paths
parent: modecontroller.backend.baseline.usecases
tags: [baseline]
name: {zh: "路径与受管口径", en: "Paths & Managed Set"}
description:
  zh: >
      基线根、清单、官方清单、文件目录、游戏目录、受管模块——全项目同一口径，只在这里定义。
      
  en: >
      基线根、清单、官方清单、文件目录、游戏目录、受管模块——全项目同一口径，只在这里定义。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.320Z"
fingerprint: bd4678dff8c0e288de48cd8b747e9780ac97b82922a8cdb296b146100c3408fe
source:
  - path: "endfieldmodcontroller/usecases/baseline/paths.py"
apis:
  - protocol: rpc
    path: "baseline.paths.base_dir"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.paths.game_dir"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
