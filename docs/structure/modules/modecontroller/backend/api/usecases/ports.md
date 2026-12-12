---
uid: 4ce84676
id: modecontroller.backend.api.usecases.ports
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      Observe / State / Clock 三个端口的形状与会话状态键表。
      
  en: >
      Observe / State / Clock 三个端口的形状与会话状态键表。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.640Z"
fingerprint: 944d5565fd415d54e99b6149a24e3f64fc59e0f300cee2af7ef8f4a0c321eb94
source:
  - path: "endfieldmodcontroller/usecases/session/ports.py"
    line: 1
    end_line: 95
apis:
  - protocol: rpc
    path: "session.ports.Observe"
    description:
      zh: >
          对外接口 Observe
          
      en: >
          Public entry Observe
          
  - protocol: rpc
    path: "session.ports.State"
    description:
      zh: >
          对外接口 State
          
      en: >
          Public entry State
          
  - protocol: rpc
    path: "session.ports.Clock"
    description:
      zh: >
          对外接口 Clock
          
      en: >
          Public entry Clock
          
---
