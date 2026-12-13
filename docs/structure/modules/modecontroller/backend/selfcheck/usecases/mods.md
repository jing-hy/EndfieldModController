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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.977Z"
fingerprint: ceb02e19052b24cc3daa415907b21ae5a545adcd65976ce3864caf93641c2dc5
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
