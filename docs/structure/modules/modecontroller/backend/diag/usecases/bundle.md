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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.710Z"
fingerprint: c28153ebce662fb27e77df63d108b98e18da89b42a0c955ab2a51f819055f8d4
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
