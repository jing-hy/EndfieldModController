---
uid: f686d18a
id: modecontroller.backend.builtin.interface.offline
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "离线包定位", en: "Offline Packages"}
description:
  zh: >
      离线依赖包里这一项被放在哪、解析出可用路径（离线优先时一个请求都不发）。
      
  en: >
      离线依赖包里这一项被放在哪、解析出可用路径（离线优先时一个请求都不发）。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.320Z"
fingerprint: 3e271a1105c4589be0eff4c25f99442f7a44d239512f68505993f1ccc3fa7a11
source:
  - path: "endfieldmodcontroller/builtin/offline.py"
apis:
  - protocol: rpc
    path: "builtin.offline.resolve"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
---
