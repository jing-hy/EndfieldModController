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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.333Z"
fingerprint: f6872203dc9b223153b9f61c37b6e249a56c12d07b841c5b057991ee4f04e2f3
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
