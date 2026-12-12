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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.658Z"
fingerprint: d5c71765e84289e7f1e2b4c4ab1e3d7d44508196edcfaa2e89536ec4c0c0403d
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
