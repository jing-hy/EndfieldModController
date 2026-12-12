---
uid: 20b4a92a
id: modecontroller.backend.components.assets-runtime.usecases.repair
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "资产基线修复", en: "Orchestrate"}
description:
  zh: >
      把与基线不一致的随包组件重新展开：覆盖前先留一份 .bak-before-baseline-restore（只留第一份），备份失败就不覆盖；运行库按本机架构重选而不是照旧展开。在线组件（feed）不在这里修。
      
  en: >
      Re-expands bundled components that deviate from the baseline: keeps one .bak-before-baseline-restore before overwriting and refuses to overwrite when the backup fails; the runtime is re-selected by this machine's architectures. Online components such as the feeder are not repaired here.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.479Z"
fingerprint: 417571b64943d1f41447cc109ca82c715721aa60a9776c16ef950e52cd748d59
source:
  - path: "endfieldmodcontroller/usecases/assets/repair.py"
    line: 1
    end_line: 94
apis:
  - protocol: rpc
    path: "repair_mismatched"
    description:
      zh: >
          按基线重新展开偏离项并留备份
          
      en: >
          Re-expands deviating items per baseline and keeps backups
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.install
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
---
