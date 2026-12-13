---
uid: 236c5a33
id: modecontroller.backend.selfcheck.usecases.assets
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "随包资产", en: "Bundled Assets"}
description:
  zh: >
      随包资产展开与组件版本一致性。
      
  en: >
      随包资产展开与组件版本一致性。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.976Z"
fingerprint: f781242cee65d60dc02b7b16ce4b124a2c10a3f6a637d093a0aebeebacbe5625
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/assets.py"
    line: 1
    end_line: 157
apis:
  - protocol: rpc
    path: "selfcheck.assets.checkbundledassets"
    description:
      zh: >
          对外接口 check_bundled_assets
          
      en: >
          Public entry check_bundled_assets
          
  - protocol: rpc
    path: "selfcheck.assets.checkbundledversions"
    description:
      zh: >
          对外接口 check_bundled_versions
          
      en: >
          Public entry check_bundled_versions
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
