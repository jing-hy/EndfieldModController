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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.352Z"
fingerprint: 4d5e8a1b8384f0f95d8ff1d63bc7db4de3cec08d3f574d253ea06fd1d925d657
source:
  - path: "endfieldmodcontroller/launch/reshade_runtime.py"
    line: 1
    end_line: 548
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.state
    label: {zh: "导入并使用", en: "imports and uses"}
---
