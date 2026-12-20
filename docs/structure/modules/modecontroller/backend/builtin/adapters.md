---
uid: e3e7e4cf
id: modecontroller.backend.builtin.adapters
parent: modecontroller.backend.builtin
tags: [builtin]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把 11 个端口逐个薄转发到接口层与既有门面（github / offline_deps / dependencies / crashwatch / game_clean / reshade_integration / initialize / fsutil），零判断。
      
  en: >
      把 11 个端口逐个薄转发到接口层与既有门面（github / offline_deps / dependencies / crashwatch / game_clean / reshade_integration / initialize / fsutil），零判断。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 618ee1a7b02a8d380a4d45080c89e4ce8525a6a1eac6d3d0eac21f105100c8e7
source:
  - path: "endfieldmodcontroller/adapters/builtin_ports.py"
    line: 1
    end_line: 253
apis:
  - protocol: rpc
    path: "builtin.ports.build"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.interface.files
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.archives
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.upstream
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.offline
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.procs
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.targets
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.notes
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.interface.vcruntime
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.builtin.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
