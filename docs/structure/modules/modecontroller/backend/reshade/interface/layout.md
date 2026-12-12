---
uid: 92104ccc
id: modecontroller.backend.reshade.interface.layout
parent: modecontroller.backend.reshade.interface
tags: [reshade]
name: {zh: "外部布局与位置", en: "External Layout"}
description:
  zh: >
      随包 addon 在哪、系统字体目录、ProgramData、System32 同名模块、XXMI 配置与日志、有限层级的扫盘。只回答东西在哪。
      
  en: >
      Where the bundled add-on lives, the system font folder, ProgramData, the System32 module, XXMI config and logs, bounded scanning. Answers where, never whether.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.566Z"
fingerprint: b3818214fbf66012f37e307a66e1aab39f0fd69a85af6a2164a8cc3e0cec8ba1
source:
  - path: "endfieldmodcontroller/reshade/layout.py"
    line: 1
    end_line: 162
apis:
  - protocol: rpc
    path: "reshade_integration.built_addon_path"
    description:
      zh: >
          随包的自研面板 addon 在哪（发布版也命中）。
          
      en: >
          Where the bundled panel add-on lives (hits in frozen builds too).
          
deps:
  - kind: reference
    to: modecontroller.backend.reshade.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.config.model
    label: {zh: "调用其函数", en: "Calls its functions"}
---
