---
uid: b1d0d004
id: modecontroller.backend.launch.dlss5-targets
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "DLSS5 注入目标", en: "DLSS5 Targets"}
description:
  zh: >
      DLSS5 注入目标清单与开关。
      
  en: >
      DLSS5 injection targets and switches.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.537Z"
fingerprint: deb0446c4212b2aefa2f6a0c9b2d93018dbaed4f34fb1904d07e55e5a4e869e2
source:
  - path: "endfieldmodcontroller/launch/dlss5_targets.py"
    line: 1
    end_line: 183
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.signing
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.efmi-layout
    label: {zh: "导入并使用", en: "imports and uses"}
---
