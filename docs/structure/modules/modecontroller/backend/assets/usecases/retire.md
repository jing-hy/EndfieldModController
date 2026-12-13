---
uid: 1c229b9c
id: modecontroller.backend.assets.usecases.retire
parent: modecontroller.backend.assets.usecases
tags: [issue30, assets]
name: {zh: "退役资产停放", en: "Orchestrate"}
description:
  zh: >
      计划态：退役资产停放。
      
  en: >
      Orchestrate stale asset retirement
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.912Z"
fingerprint: 1fca70d0b7b0d69f59bad9c1dc8fbd30810c57cf437fab8dcb8bb471feb33457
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
    to: modecontroller.backend.assets.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.assets.usecases.sources
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: reference
    to: modecontroller.backend.assets.usecases.ports
    label: {zh: "导入并使用", en: "Imports and uses"}
---
