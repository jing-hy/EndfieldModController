---
uid: 2c7c8c20
id: modecontroller.backend.selfcheck.usecases.staging
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "暂存与库源", en: "Staging"}
description:
  zh: >
      暂存与库源完整性检查。
      
  en: >
      暂存与库源完整性检查。
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.837Z"
fingerprint: ece326b54157ac8e9e5903cebed65cb96e3cecef6a901ba1463578f9c2e547a7
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/staging.py"
    line: 1
    end_line: 148
apis:
  - protocol: rpc
    path: "selfcheck.staging.stageandprepare"
    description:
      zh: >
          对外接口 stage_and_prepare
          
      en: >
          Public entry stage_and_prepare
          
  - protocol: rpc
    path: "selfcheck.staging.brokeninis"
    description:
      zh: >
          对外接口 broken_inis
          
      en: >
          Public entry broken_inis
          
  - protocol: rpc
    path: "selfcheck.staging.librarysourcesbroken"
    description:
      zh: >
          对外接口 library_sources_broken
          
      en: >
          Public entry library_sources_broken
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
