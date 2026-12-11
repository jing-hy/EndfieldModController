---
uid: 0d6b92f2
id: modecontroller.backend.diag.usecases.bundle
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "诊断包编排", en: "Diagnostic Bundle"}
description:
  zh: >
      唯一编排：采集清单 → 各段摘要 → 打包 zip。
      
  en: >
      唯一编排：采集清单 → 各段摘要 → 打包 zip。
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.995Z"
fingerprint: e44ad4e377de384bbbf8133ec5080259d6d35a138a972bb60266cbc0b86f90b0
source:
  - path: "endfieldmodcontroller/usecases/diag/bundle.py"
    line: 1
    end_line: 100
apis:
  - protocol: rpc
    path: "create_diagnostic_bundle"
    description:
      zh: >
          对外接口 create_diagnostic_bundle
          
      en: >
          Public entry create_diagnostic_bundle
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.bundle-collect
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.bundle-summary
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.collect
    label: {zh: "同层用例", en: "sibling use case"}
---
