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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.355Z"
fingerprint: f5f86c8f058ed03e93745b347bb0f02d11d0c44c24df35a19a20ed8c4558389b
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
