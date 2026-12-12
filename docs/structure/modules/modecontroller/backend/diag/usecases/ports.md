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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.715Z"
fingerprint: ace6592ad1a306173eb7d09b3e4cf36563084b48b11db94a50c1c5bc2f83c2af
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
