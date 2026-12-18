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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.740Z"
fingerprint: 2f638e7525f3e7b4c691443c51a7c0838b26208f4f68b6a80c0963c7f7c1f5b3
source:
  - path: "endfieldmodcontroller/launch/dlss5_targets.py"
    line: 1
    end_line: 176
apis:
  - protocol: rpc
    path: "launch.dlss5_targets.dlss5_injection_targets"
    description:
      zh: >
          本方案写进 XXMI 注入库的内容：DLSS5 的 d3d12.dll + EFMI 的 d3d11.dll。
          
      en: >
          Public entry dlss5_injection_targets of DLSS5 Targets.
          
  - protocol: rpc
    path: "launch.dlss5_targets.configure_dlss5_injection"
    description:
      zh: >
          开/关**注入库**：改写 XXMI 的 EFMI `extra_libraries`（可回滚）。
          
      en: >
          Public entry configure_dlss5_injection of DLSS5 Targets.
          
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
