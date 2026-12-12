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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.574Z"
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
