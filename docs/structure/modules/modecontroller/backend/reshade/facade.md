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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.968Z"
fingerprint: bad88d8dab87add603590ef50dc516d59ad0dc628ffc3135c84718336ed15306
source:
  - path: "endfieldmodcontroller/reshade_integration.py"
    line: 1
    end_line: 373
apis:
  - protocol: rpc
    path: "reshade_integration.panel_base_dirs"
    description:
      zh: >
          面板要落地的目录（按优先级）。
          
      en: >
          Public entry panel_base_dirs of ReShade Integration Facade.
          
  - protocol: rpc
    path: "reshade_integration.reshade_base_wanted"
    description:
      zh: >
          当前配置下，ReShade 底座到底会不会被注入进程（判据唯一来源）。
          
      en: >
          Public entry reshade_base_wanted of ReShade Integration Facade.
          
  - protocol: rpc
    path: "reshade_integration.firstperson_camera_wanted"
    description:
      zh: >
          用户要不要用第一人称（读生效那份 ReShade.ini 的 [endfield-enhancer]）。
          
      en: >
          Public entry firstperson_camera_wanted of ReShade Integration Facade.
          
  - protocol: rpc
    path: "reshade_integration.takeover_possible"
    description:
      zh: >
          面板真的能出现在游戏里吗（"锁键"必须先过这一关）。
          
      en: >
          Public entry takeover_possible of ReShade Integration Facade.
          
  - protocol: rpc
    path: "reshade_integration.ensure_panel_font"
    description:
      zh: >
          让 ReShade 用带中文字形的字体（只在原来为空时写）。
          
      en: >
          Public entry ensure_panel_font of ReShade Integration Facade.
          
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
