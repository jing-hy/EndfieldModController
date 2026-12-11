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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.351Z"
fingerprint: 907161e97b199dd160a2f5927ba453e446097c6b5c7ddfc7827677a52151126c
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
