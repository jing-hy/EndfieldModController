---
uid: 6b3a02d9
id: modecontroller.backend.library.usecases.deps
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "依赖检查", en: "Dependency Check"}
description:
  zh: >
      默认依赖表、需要的依赖名汇总与缺失判定。
      
  en: >
      默认依赖表、需要的依赖名汇总与缺失判定。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.765Z"
fingerprint: 3a1e0b96bdd63882b632d0f736adb6f9c4f286d255baeb79088cd4e9acf038f0
source:
  - path: "endfieldmodcontroller/usecases/library/deps.py"
    line: 1
    end_line: 73
apis:
  - protocol: rpc
    path: "dependency_key_of"
    description:
      zh: >
          对外接口 dependency_key_of
          
      en: >
          Public entry dependency_key_of
          
  - protocol: rpc
    path: "collect_required_dependency_names"
    description:
      zh: >
          对外接口 collect_required_dependency_names
          
      en: >
          Public entry collect_required_dependency_names
          
  - protocol: rpc
    path: "check_dependencies"
    description:
      zh: >
          对外接口 check_dependencies
          
      en: >
          Public entry check_dependencies
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.models
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.library.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
