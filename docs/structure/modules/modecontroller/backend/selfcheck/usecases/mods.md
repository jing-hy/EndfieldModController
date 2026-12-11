---
uid: 1e74518e
id: modecontroller.backend.selfcheck.usecases.mods
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "Mod 冲突", en: "Mod Conflicts"}
description:
  zh: >
      同名资源与互斥 Mod 的冲突汇总。
      
  en: >
      同名资源与互斥 Mod 的冲突汇总。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.381Z"
fingerprint: 8c3ba133225b9e9b0cd033f345ddb3c47c5848f0a1fafad698558fbaf16fba68
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/mods.py"
    line: 1
    end_line: 193
apis:
  - protocol: rpc
    path: "selfcheck.mods.resourceids"
    description:
      zh: >
          对外接口 resource_ids
          
      en: >
          Public entry resource_ids
          
  - protocol: rpc
    path: "selfcheck.mods.conflictsummary"
    description:
      zh: >
          对外接口 conflict_summary
          
      en: >
          Public entry conflict_summary
          
  - protocol: rpc
    path: "selfcheck.mods.checkmodconflicts"
    description:
      zh: >
          对外接口 check_mod_conflicts
          
      en: >
          Public entry check_mod_conflicts
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
