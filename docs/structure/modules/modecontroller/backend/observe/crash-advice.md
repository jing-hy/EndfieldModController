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
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.243Z"
fingerprint: a3a801b30d6bf610e66976466f0248abf4a5f8e26f3bd8a89b8ce3252c87d228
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
