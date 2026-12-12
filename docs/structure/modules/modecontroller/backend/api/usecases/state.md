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
      
revision: ba25faff386a2e782de9a5920aaef53c9a298a53
updated_at: "2026-12-12T05:02:24.370Z"
fingerprint: 9eba514edeae8420e7f58ad4c4dc8d387764c4313d028cd36def4f77ef3cf39d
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
