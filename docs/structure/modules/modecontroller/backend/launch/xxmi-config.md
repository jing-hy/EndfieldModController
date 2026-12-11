---
uid: 8189747d
id: modecontroller.backend.launch.xxmi-config
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "XXMI 配置", en: "XXMI Config"}
description:
  zh: >
      XXMI 侧配置读写：可用性、游戏目录、额外库、注入状态。
      
  en: >
      XXMI configuration reads and writes.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.504Z"
fingerprint: efc0bd7a250ec26047e603e298f1a50bf45964981d46bad67bf8a83e0dec28ed
source:
  - path: "endfieldmodcontroller/launch/xxmi_config.py"
    line: 1
    end_line: 305
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.procs
    label: {zh: "导入并使用", en: "imports and uses"}
---
