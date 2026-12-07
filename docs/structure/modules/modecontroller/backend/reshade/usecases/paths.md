---
uid: 45592cf8
id: modecontroller.backend.reshade.usecases.paths
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "清单落点", en: "Manifest Locations"}
description:
  zh: >
      五份状态文件放在哪（集成文件 / 安全模式 / dxgi 交换 / 全局应用 / 注入清理）：纯路径推导，零 IO。
      
  en: >
      Where the five state files live (integration, safe mode, dxgi swap, global apps, injection clean-up): pure path derivation, zero IO.
      
revision: 6e70e0b56e3ebd51f5ee81e6fd6dad2b02b05e70
updated_at: "2026-12-07T14:07:54.841Z"
fingerprint: 5a7bb2303fec235babc1a3ffe789b1232ced5d852352de3b1fad3e92434daa5a
source:
  - path: "endfieldmodcontroller/usecases/reshade/paths.py"
    line: 1
    end_line: 37
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
