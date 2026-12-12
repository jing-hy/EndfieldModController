---
uid: 2db2b450
id: modecontroller.backend.launch.safe-mode
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "安全模式与代理", en: "Safe Mode & Proxy"}
description:
  zh: >
      反作弊安全模式与 d3d12 代理切换（原状记忆 + 还原）。
      
  en: >
      Anti-cheat safe mode and d3d12 proxy switching.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.522Z"
fingerprint: c658bd5ed1c31f8cb224625aedc08c721c323d3be395336eb8a3c5c8e23759f8
source:
  - path: "endfieldmodcontroller/launch/safe_mode.py"
    line: 1
    end_line: 263
apis: []
deps:
  - kind: call
    to: modecontroller.backend.launch.errors
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.fs
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.spawn
    label: {zh: "导入并使用", en: "imports and uses"}
  - kind: call
    to: modecontroller.backend.launch.xxmi-config
    label: {zh: "导入并使用", en: "imports and uses"}
---
