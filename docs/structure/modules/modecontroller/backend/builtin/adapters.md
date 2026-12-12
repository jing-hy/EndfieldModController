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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.472Z"
fingerprint: 0cf961280558e8ca9ee500c47984709d2a328600276106f57ef9dd8c2c521d3a
source:
  - path: "endfieldmodcontroller/adapters/builtin_ports.py"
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
