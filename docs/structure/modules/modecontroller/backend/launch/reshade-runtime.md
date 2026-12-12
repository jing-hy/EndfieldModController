---
uid: 1e290b91
id: modecontroller.backend.launch.reshade-runtime
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "ReShade 底座", en: "ReShade Runtime"}
description:
  zh: >
      ReShade 底座与生效 ini 的同步（enhancer / style 两段）。
      
  en: >
      ReShade runtime and effective ini synchronisation.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.540Z"
fingerprint: 561d32d82bf0245ac4dd30d291e60f313bffce08f3efa0b0fd24d97f93d085ac
source:
  - path: "endfieldmodcontroller/launch/reshade_runtime.py"
    line: 1
    end_line: 548
apis:
  - protocol: rpc
    path: "launch.reshade-runtime.FILL_IF_ABSENT_KEYS"
    description:
      zh: >
          FILL_IF_ABSENT_KEYS
          
      en: >
          FILL_IF_ABSENT_KEYS
          
deps:
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
