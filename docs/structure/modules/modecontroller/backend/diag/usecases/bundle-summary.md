---
uid: ce098541
id: modecontroller.backend.diag.usecases.bundle-summary
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "诊断包摘要装配", en: "Bundle Summary"}
description:
  zh: >
      summary 各段的顺序与内容（全仓唯一处）。
      
  en: >
      summary 各段的顺序与内容（全仓唯一处）。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.333Z"
fingerprint: 85a664b2f61d466ec4846471d075f5632ae0690d273595346e2e68ce88c01822
source:
  - path: "endfieldmodcontroller/usecases/diag/bundle_summary.py"
    line: 1
    end_line: 96
apis:
  - protocol: rpc
    path: "build_summary"
    description:
      zh: >
          对外接口 build_summary
          
      en: >
          Public entry build_summary
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.summary-addon
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.summary-dirs
    label: {zh: "同层用例", en: "sibling use case"}
---
