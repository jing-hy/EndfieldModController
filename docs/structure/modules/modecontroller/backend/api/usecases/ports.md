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
revision: b7adfb7d60257c58444f9a44463e50dd4817980d
updated_at: "2026-12-10T17:29:54.695Z"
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
