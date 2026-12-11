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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.993Z"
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
