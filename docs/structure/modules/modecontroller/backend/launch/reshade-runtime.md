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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.752Z"
fingerprint: 078748b47b22cd1cc7dca422a14f9050f0a26c0b895e1472de1278d62f69b62d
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
