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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.320Z"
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
