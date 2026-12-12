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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.658Z"
fingerprint: 4d5e8a1b8384f0f95d8ff1d63bc7db4de3cec08d3f574d253ea06fd1d925d657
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
