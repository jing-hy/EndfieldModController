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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:59:31.846Z"
fingerprint: 1d6cb0a50a4b3398bd428d0c52c670bdb3b2fb3f780e26b8b724072ffbae4d47
source:
  - path: "endfieldmodcontroller/usecases/crash/advice.py"
    line: 1
    end_line: 76
  - path: "endfieldmodcontroller/usecases/crash/forensics.py"
    line: 1
    end_line: 58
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
