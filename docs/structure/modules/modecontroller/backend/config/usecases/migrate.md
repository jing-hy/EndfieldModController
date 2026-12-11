---
uid: a0484937
id: modecontroller.backend.config.usecases.migrate
parent: modecontroller.backend.config.usecases
tags: [config, usecases]
name: {zh: "一次性默认值迁移", en: "One-time Migrations"}
description:
  zh: >
      老配置里躺着的显式值，靠改默认值动不了：主题白名单与旧主题映射、热键整合默认、EFMI 注入库顺序、DLSS5 显卡支持范围、乳摇切割。共同纪律是探测失败一个字都不改、也不置标记，以及用户自己设过的不动。
      
  en: >
      Explicit values already in old configs ignore changed defaults: the theme whitelist and legacy mapping, the hotkey default, the EFMI injection order, the DLSS5 GPU scope, and the jiggle cut-over. The shared rules are never change anything (or set the marker) when a probe fails, and never touch what the user chose.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.330Z"
fingerprint: 3078b3275ee360562628f7dc26e1f0e5d35c23e375efff6d3dd61b14c2ea1a95
source:
  - path: "endfieldmodcontroller/usecases/config/migrate.py"
    line: 1
    end_line: 153
apis:
  - protocol: rpc
    path: "config.usecases.migrate:apply_value_whitelists"
    description:
      zh: >
          主题/强调色/NSFW/语言白名单
          
      en: >
          Theme/accent/NSFW/language whitelists
          
  - protocol: rpc
    path: "config.usecases.migrate:apply_gpu_defaults"
    description:
      zh: >
          按显卡范围定 DLSS5 默认（探测失败不动）
          
      en: >
          DLSS5 default by GPU scope
          
  - protocol: rpc
    path: "config.usecases.migrate:apply_secondary_motion_policy"
    description:
      zh: >
          乳摇改走注入库（只做一次）
          
      en: >
          Jiggle cut-over to injection (once)
          
deps:
  - kind: dataflow
    to: modecontroller.backend.config.defaults
    to_api: "rpc:config_defaults:THEME_BASES"
    label: {zh: "用白名单判合法值", en: "Uses whitelists"}
  - kind: reference
    to: modecontroller.backend.config.usecases.ports
    label: {zh: "经端口问显卡与注入源", en: "Asks ports for GPU and source"}
---
