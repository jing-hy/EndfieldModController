---
uid: b1312475
id: modecontroller.backend.selfcheck.usecases.runtime-libs
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "运行库自检", en: "Runtime Libraries"}
description:
  zh: >
      VC++ 只报不改、游戏目录 DLSS 运行库。
      
  en: >
      VC++ 只报不改、游戏目录 DLSS 运行库。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.837Z"
fingerprint: 23f7577e3e7cd4a7ab9922c08ef2528bc12d5198998e5b2ac88381db0b324787
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/runtime_libs.py"
    line: 1
    end_line: 158
apis:
  - protocol: rpc
    path: "selfcheck.runtimelibs.vcruntimeoutdated"
    description:
      zh: >
          对外接口 vc_runtime_outdated
          
      en: >
          Public entry vc_runtime_outdated
          
  - protocol: rpc
    path: "selfcheck.runtimelibs.vcruntimesummary"
    description:
      zh: >
          对外接口 vc_runtime_summary
          
      en: >
          Public entry vc_runtime_summary
          
  - protocol: rpc
    path: "selfcheck.runtimelibs.checkvcruntime"
    description:
      zh: >
          对外接口 check_vc_runtime
          
      en: >
          Public entry check_vc_runtime
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
