---
uid: b2000005
id: modecontroller.web.domain.modlib
parent: modecontroller.web.domain
tags: [frontend, domain]
name: {zh: "Mod 库分组与互斥", en: "Mod Library Rules"}
description:
  zh: >
      分组/搜索/角色过滤/「其他」名单/勾选互斥。
      
  en: >
      Grouping, filtering, selection exclusivity.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.028Z"
fingerprint: 0a6601e1bc33d290de06458e8e31940521f30f87ad77d987dcbe2ccbd0dd7209
source:
  - path: "frontend/src/domain/modlib.ts"
apis:
  - protocol: rpc
    path: "domain.modlib.OTHER_GROUP_NAME"
    description:
      zh: >
          OTHER_GROUP_NAME 的对外入口。
          
      en: >
          Public entry OTHER_GROUP_NAME of Mod Library Rules.
          
  - protocol: rpc
    path: "domain.modlib.groupNameOf"
    description:
      zh: >
          groupNameOf 的对外入口。
          
      en: >
          Public entry groupNameOf of Mod Library Rules.
          
  - protocol: rpc
    path: "domain.modlib.isLibraryMod"
    description:
      zh: >
          isLibraryMod 的对外入口。
          
      en: >
          Public entry isLibraryMod of Mod Library Rules.
          
  - protocol: rpc
    path: "domain.modlib.groupLibraryMods"
    description:
      zh: >
          groupLibraryMods 的对外入口。
          
      en: >
          Public entry groupLibraryMods of Mod Library Rules.
          
  - protocol: rpc
    path: "domain.modlib.toggleSelection"
    description:
      zh: >
          toggleSelection 的对外入口。
          
      en: >
          Public entry toggleSelection of Mod Library Rules.
          
  - protocol: rpc
    path: "domain.modlib.selectedIds"
    description:
      zh: >
          selectedIds 的对外入口。
          
      en: >
          Public entry selectedIds of Mod Library Rules.
          
---
