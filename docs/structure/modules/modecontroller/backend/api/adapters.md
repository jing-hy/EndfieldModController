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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.594Z"
fingerprint: 4a9f4b6886b9114e88c0134fabea08763781906a0d751d6e02f935e23f1f0cea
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
