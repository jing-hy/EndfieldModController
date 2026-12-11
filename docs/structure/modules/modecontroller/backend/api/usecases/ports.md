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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.305Z"
fingerprint: 6fb7fa1faa88ae7ac12e753e547f4ccf7f0aced58f3c7845a3cddfffe9957d2a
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
