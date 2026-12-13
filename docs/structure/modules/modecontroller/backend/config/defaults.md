---
uid: decf2e6a
id: modecontroller.backend.config.defaults
parent: modecontroller.backend.config
tags: [config, data]
name: {zh: "配置默认值与白名单", en: "Config Defaults & Whitelists"}
description:
  zh: >
      纯数据：主题明暗底与强调色两份白名单（必须与前端完全一致，否则用户选的配色存不住、下次启动被静默改回浅色）、旧主题到强调色的映射、数据根相对字段清单与布局标志段。零判断零 IO。
      
  en: >
      Pure data: the two theme whitelists (they must match the frontend exactly, or a chosen palette is silently reset on the next start), the legacy-theme to accent map, and the data-root-relative field list with its layout markers. No rules, no IO.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.921Z"
fingerprint: fdbab19c2f2a5de9faf71236e420f98ed986d54491093ebb0e904a398bbe0e43
source:
  - path: "endfieldmodcontroller/config_defaults.py"
    line: 1
    end_line: 57
apis:
  - protocol: rpc
    path: "config_defaults:THEME_BASES"
    description:
      zh: >
          明暗底色白名单
          
      en: >
          Theme base whitelist
          
  - protocol: rpc
    path: "config_defaults:THEME_ACCENTS"
    description:
      zh: >
          强调色白名单
          
      en: >
          Theme accent whitelist
          
  - protocol: rpc
    path: "config_defaults:DATA_ROOT_RELATIVE_FIELDS"
    description:
      zh: >
          本该相对数据根存的路径字段
          
      en: >
          Fields stored relative to the data root
          
---
