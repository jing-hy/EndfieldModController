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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.521Z"
fingerprint: d0ed0346f8d4daec05bca599e5e4eab09b5d7ebda61a4fe733fb21cb9c10005b
source:
  - path: "endfieldmodcontroller/launch/importers.py"
    line: 1
    end_line: 519
apis: []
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
