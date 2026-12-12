---
uid: f610913c
id: modecontroller.backend.reshade.usecases.ports
parent: modecontroller.backend.reshade.usecases
tags: [reshade]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      ReShade 要外部提供哪四种能力：文件、布局、本机环境、留痕。只写形状，不写实现。
      
  en: >
      The four capabilities ReShade needs from outside: files, layout, machine environment, logging. Shapes only.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.816Z"
fingerprint: ac4e1ff66c060f3bdbdd02a3d0a3c0d4946497b50da9c5988fc7c5fa3b42b594
source:
  - path: "endfieldmodcontroller/usecases/reshade/ports.py"
    line: 1
    end_line: 123
apis:
  - protocol: rpc
    path: "reshade.ports.Files"
    description:
      zh: >
          Files
          
      en: >
          Files
          
---
