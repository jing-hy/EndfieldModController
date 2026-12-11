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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.371Z"
fingerprint: 06941412bef1619e550b90a27c79cec8d53468a56ee564a52308df9de2dfa4c7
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
