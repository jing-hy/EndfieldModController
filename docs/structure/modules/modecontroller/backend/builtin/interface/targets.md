---
uid: b8482a16
id: modecontroller.backend.builtin.interface.targets
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "XXMI 目录探测", en: "XXMI Targets"}
description:
  zh: >
      XXMI 根目录与 `XXMI Launcher.exe` 定位（用户自己那份也要认）。
      
  en: >
      XXMI 根目录与 `XXMI Launcher.exe` 定位（用户自己那份也要认）。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.671Z"
fingerprint: c61c6cae6b5b052bf318bc2af23c7f539aad9c83829e990c3c5b0fe8ffb9b3ad
source:
  - path: "endfieldmodcontroller/builtin/targets.py"
apis:
  - protocol: rpc
    path: "builtin.targets.find_exe"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
