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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.524Z"
fingerprint: 117eb7a080b44de396a12517961773c73c876149dc6d49482a52a5e06002f900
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
