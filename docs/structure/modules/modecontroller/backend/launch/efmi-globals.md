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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.748Z"
fingerprint: dba550cb3c8a28c5f8be16a8026b260ae36a4c43f34aac108a4470f274d60d95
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
