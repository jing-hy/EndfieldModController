---
uid: 1c229b9c
id: modecontroller.backend.components.assets-runtime.usecases.retire
parent: modecontroller.backend.components.assets-runtime.usecases
tags: [issue30, assets]
name: {zh: "退役资产停放", en: "Orchestrate"}
description:
  zh: >
      计划态：退役资产停放。
      
  en: >
      Orchestrate stale asset retirement
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.309Z"
fingerprint: 628f6eccfabb644c02d87aeef4e1b674658d8b99b3c3346f8ce725c6036f41fa
source:
  - path: "endfieldmodcontroller/usecases/assets/retire.py"
    line: 1
    end_line: 69
apis:
  - protocol: rpc
    path: "retire_stale_nr_addons"
    description:
      zh: >
          搬走退役 NR 引擎并核对新版是否在清单里
          
      en: >
          Moves retired NR addons away and verifies the new entry exists
          
deps:
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.components.assets-runtime.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.components.assets-runtime.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
