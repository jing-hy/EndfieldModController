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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 25631b103f4749b587fe2175915889730b56e1a59d54862e8ce0eadf91de3495
source:
  - path: "endfieldmodcontroller/usecases/session/state.py"
    line: 1
    end_line: 517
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
