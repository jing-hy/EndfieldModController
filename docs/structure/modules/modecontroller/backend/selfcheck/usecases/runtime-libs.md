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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.373Z"
fingerprint: eb07ae0b36877b4f7d37e1c0ac21648258f6c98140eb96e5cdec31b001e19ec7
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
