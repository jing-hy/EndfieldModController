---
uid: "0297e474"
id: modecontroller.backend.diag.usecases.ports
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      Files/Processes/Shell/Paths/Archives/Observe 六组 Protocol。
      
  en: >
      Files/Processes/Shell/Paths/Archives/Observe 六组 Protocol。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.337Z"
fingerprint: 6e38a648ffea386f1dcfa6c96264ec09233704ad28477dfc8c07a8b5b3ad36f3
source:
  - path: "endfieldmodcontroller/usecases/diag/ports.py"
    line: 1
    end_line: 301
apis:
  - protocol: rpc
    path: "Paths"
    description:
      zh: >
          对外接口 Paths
          
      en: >
          Public entry Paths
          
  - protocol: rpc
    path: "diag.ports.Files"
    description:
      zh: >
          对外接口 Files
          
      en: >
          Public entry Files
          
  - protocol: rpc
    path: "Processes"
    description:
      zh: >
          对外接口 Processes
          
      en: >
          Public entry Processes
          
---
