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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.683Z"
fingerprint: 31dc864f384360818af74403f4ed64546abad329ea8f8a66e6c20a9f5bb296e9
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
