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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.982Z"
fingerprint: 9c5c9d750fff21bafd08ec8e5c1c38507135cfecc74e92d725ba5cb20dc4962e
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
