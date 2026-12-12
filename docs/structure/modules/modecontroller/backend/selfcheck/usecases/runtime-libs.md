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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.562Z"
fingerprint: 48373686260364bfd5ed6790fd6cd308912e561feb78a30cd44f159ddc0745f8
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
