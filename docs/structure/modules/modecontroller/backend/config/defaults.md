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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.989Z"
fingerprint: 58be11dc888bcbd1aba0c341c80c776f05b1c674b006964c339218f6ce59d171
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
