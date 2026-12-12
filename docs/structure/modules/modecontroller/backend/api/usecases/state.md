---
uid: 76de2502
id: modecontroller.backend.api.usecases.state
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "会话状态", en: "Session State"}
description:
  zh: >
      缓存代际、首启、总闸一致性、选择裁剪、配置热重载。
      
  en: >
      缓存代际、首启、总闸一致性、选择裁剪、配置热重载。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.463Z"
fingerprint: 6105808a793afbc24313dd572f259d5f44b942c582bb1b4114211588c63e0f14
source:
  - path: "endfieldmodcontroller/usecases/session/state.py"
    line: 1
    end_line: 487
apis:
  - protocol: rpc
    path: "session.state.mods_generation"
    description:
      zh: >
          对外接口 mods_generation
          
      en: >
          Public entry mods_generation
          
  - protocol: rpc
    path: "session.state.invalidate_mods"
    description:
      zh: >
          对外接口 invalidate_mods
          
      en: >
          Public entry invalidate_mods
          
  - protocol: rpc
    path: "session.state.mods_snapshot"
    description:
      zh: >
          对外接口 mods_snapshot
          
      en: >
          Public entry mods_snapshot
          
---
