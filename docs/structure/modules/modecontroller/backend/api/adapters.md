---
uid: c0e4b783
id: modecontroller.backend.api.adapters
parent: modecontroller.backend.api
tags: [api]
name: {zh: "端口实现", en: "Port Implementation"}
description:
  zh: >
      Observe / State / Clock 三个端口的薄转发（零判断）。
      
  en: >
      Observe / State / Clock 三个端口的薄转发（零判断）。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.311Z"
fingerprint: ab726e0bd3f9ac48e1c257d2df1e1e10c5fdc698e4aa1c6aa3744efba6fdfa6e
source:
  - path: "endfieldmodcontroller/adapters/session_ports.py"
    line: 1
    end_line: 77
apis:
  - protocol: rpc
    path: "session.session_ports.SessionPorts"
    description:
      zh: >
          对外接口 SessionPorts
          
      en: >
          Public entry SessionPorts
          
  - protocol: rpc
    path: "session.session_ports.build_session_ports"
    description:
      zh: >
          对外接口 build_session_ports
          
      en: >
          Public entry build_session_ports
          
---
