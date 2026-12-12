---
uid: f3d5719b
id: modecontroller.backend.observe.crash-advice
parent: modecontroller.backend.observe
tags: [crash]
name: {zh: "崩溃后的下一步建议：只在崩在图形/注入链那层时才给。", en: "Crash Advice"}
description:
  zh: >
      崩溃后的下一步建议：只在崩在图形/注入链那层时才给。；归因取证汇总：把各路判据汇成一组行。
      
  en: >
      Post-crash advice and fault modules; also gathers every attribution check into one forensics list.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.537Z"
fingerprint: e5878b0b37102fb92095849f7ab5100927c7db38f0bc70028b82094cd6223c8a
source:
  - path: "endfieldmodcontroller/usecases/crash/advice.py"
    line: 1
    end_line: 82
  - path: "endfieldmodcontroller/usecases/crash/forensics.py"
    line: 1
    end_line: 57
apis:
  - protocol: rpc
    path: "crash_advice"
    description:
      zh: >
          crash_advice
          
      en: >
          crash_advice
          
  - protocol: rpc
    path: "fault_modules"
    description:
      zh: >
          fault_modules
          
      en: >
          fault_modules
          
  - protocol: rpc
    path: "crash_forensics"
    description:
      zh: >
          crash_forensics
          
      en: >
          crash_forensics
          
deps:
  - kind: call
    to: modecontroller.backend.observe.crash-ports
    label: {zh: "读取观测结论", en: "读取观测结论"}
---
