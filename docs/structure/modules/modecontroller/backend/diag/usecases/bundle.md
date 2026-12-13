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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.932Z"
fingerprint: b7a0be3070f6f879301ccfeb2c7ae4377173c3aa3dbd6a633dde98428eade84c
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
