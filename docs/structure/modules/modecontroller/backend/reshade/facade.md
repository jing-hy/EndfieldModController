---
uid: 213a9bc9
id: modecontroller.backend.reshade.facade
parent: modecontroller.backend.reshade
tags: [reshade]
name: {zh: "ReShade 集成门面", en: "ReShade Integration Facade"}
description:
  zh: >
      30 多个调用点与 12 个测试文件按名字取用的旧入口：全部常量与函数名原样导出，真正的实现在两个子包里；唯一注入端口的地方。
      
  en: >
      The legacy entry point that 30+ call sites and 12 test files use by name: every constant and function is re-exported unchanged; the real work is in the two sub-packages. The only place that injects ports.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.551Z"
fingerprint: 13876ca653ed1cc543db763dd82229bcef12b283bcc939909c9ed79ea7794354
source:
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 1
    end_line: 373
apis: []
deps:
  - kind: call
    to: modecontroller.backend.reshade.usecases.panel
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.detect
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.deploy
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.safe-mode
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.injection
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.usecases.reshade-ini
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.adapter
    label: {zh: "注入端口", en: "Injects ports"}
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.reshade.interface.layout
    label: {zh: "导入并使用", en: "Imports and uses"}
---
