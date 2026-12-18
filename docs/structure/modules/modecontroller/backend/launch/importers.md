---
uid: "01342088"
id: modecontroller.backend.launch.importers
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "注入库总装", en: "Importer Assembly"}
description:
  zh: >
      XXMI 注入库总装：ensure_injections 及配套（对齐、引导、备份还原）。
      
  en: >
      XXMI injection library assembly.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.744Z"
fingerprint: d0ed0346f8d4daec05bca599e5e4eab09b5d7ebda61a4fe733fb21cb9c10005b
source:
  - path: "endfieldmodcontroller/launch/importers.py"
    line: 1
    end_line: 512
apis:
  - protocol: rpc
    path: "launch.importers.restore_ini_backups"
    description:
      zh: >
          把 `<某个 ini>.mc.bak` 搬回原位（**`.mc.bak` 家族此前没有任何还原入口**）。
          
      en: >
          Public entry restore_ini_backups of Importer Assembly.
          
  - protocol: rpc
    path: "launch.importers.realign_component_addons"
    description:
      zh: >
          **按当前开关把所有 addon 与面板归位**（唯一实现，凡"展开过资产"的入口末尾都要调）。
          
      en: >
          Public entry realign_component_addons of Importer Assembly.
          
  - protocol: rpc
    path: "launch.importers.ensure_injections"
    description:
      zh: >
          一键启动前的完整自检。
          
      en: >
          Public entry ensure_injections of Importer Assembly.
          
  - protocol: rpc
    path: "launch.importers.bootstrap_xxmi_config"
    description:
      zh: >
          XXMI 的配置是**它首次运行时生成**的；刚从包里解压出来时并不存在。
          
      en: >
          Public entry bootstrap_xxmi_config of Importer Assembly.
          
  - protocol: rpc
    path: "launch.importers.needs_streamline_repair"
    description:
      zh: >
          纯判定：Streamline 清单被判"坏"时才需要修（判不出来按不修处理）。
          
      en: >
          Public entry needs_streamline_repair of Importer Assembly.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.procs
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.spawn
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.signing
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.addons
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.dlss5-targets
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.efmi-layout
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.xxmi-config
    label: {zh: "导入并使用", en: "imports and uses"}
---
