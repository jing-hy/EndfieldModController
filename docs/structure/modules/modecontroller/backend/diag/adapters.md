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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.704Z"
fingerprint: 2deb793606072e58ffb46382743120f666a74a6d518f0c3928debf4d1cd49f7f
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
