---
uid: af8a3341
id: modecontroller.backend.diag.adapters
parent: modecontroller.backend.diag
tags: [diagnostics]
name: {zh: "端口实现", en: "Port Implementation"}
description:
  zh: >
      把领域声明的 109 个端口方法薄转发到 diag/*，零判断。
      
  en: >
      把领域声明的 109 个端口方法薄转发到 diag/*，零判断。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.494Z"
fingerprint: 1d4e6863f80950d9fa4c9eedab24349643034e5886435c0617ae6ffc6226804f
source:
  - path: "endfieldmodcontroller/adapters/diag_ports.py"
    line: 1
    end_line: 452
apis:
  - protocol: rpc
    path: "DiagPorts"
    description:
      zh: >
          对外接口 DiagPorts
          
      en: >
          Public entry DiagPorts
          
  - protocol: rpc
    path: "diag.adapters.build_ports"
    description:
      zh: >
          对外接口 build_ports
          
      en: >
          Public entry build_ports
          
  - protocol: rpc
    path: "PathsAdapter"
    description:
      zh: >
          对外接口 PathsAdapter
          
      en: >
          Public entry PathsAdapter
          
---
