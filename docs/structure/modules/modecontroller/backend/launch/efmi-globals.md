---
uid: b1d0d006
id: modecontroller.backend.launch.efmi-globals
parent: modecontroller.backend.launch
tags: [launch]
name: {zh: "EFMI 全局变量", en: "EFMI Globals"}
description:
  zh: >
      EFMI d3dx.ini 的全局变量与早加载纠正。
      
  en: >
      EFMI d3dx.ini global keys and early-include correction.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.946Z"
fingerprint: 5bd1a56f0fc428172970e0c7fb857519348bf8b6c2201812662bafe21413f153
source:
  - path: "endfieldmodcontroller/launch/efmi_globals.py"
    line: 1
    end_line: 223
apis:
  - protocol: rpc
    path: "launch.efmi_globals.extract_global_keys"
    description:
      zh: >
          纯函数：从若干份 ini 文本里抽出 `global $xxx` 声明的键（统一小写）。
          
      en: >
          Public entry extract_global_keys of EFMI Globals.
          
  - protocol: rpc
    path: "launch.efmi_globals.ensure_efmi_library_globals"
    description:
      zh: >
          Copy global variable definitions from library-level d3dx.ini files.
          
      en: >
          Public entry ensure_efmi_library_globals of EFMI Globals.
          
  - protocol: rpc
    path: "launch.efmi_globals.ensure_efmi_early_includes"
    description:
      zh: >
          ensure_efmi_early_includes 的对外入口。
          
      en: >
          Public entry ensure_efmi_early_includes of EFMI Globals.
          
  - protocol: rpc
    path: "launch.efmi_globals.enable_efmi_debug_logging"
    description:
      zh: >
          Set a light EFMI/3DMigoto log profile: calls on, per-frame debug off.
          
      en: >
          Public entry enable_efmi_debug_logging of EFMI Globals.
          
deps:
  - kind: call
    to: modecontroller.backend.launch.fs
    label: {zh: "导入并使用", en: "imports and uses"}
---
