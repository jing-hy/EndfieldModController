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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.697Z"
fingerprint: 7762d897efdbdd70ed3e1a27f45bcc7590ebfbf16416db9ea86d23e8d1db5f5c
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
