---
uid: 9c55a94c
id: modecontroller.backend.moddl.interface.gamebanana
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "香蕉网取数", en: "GameBanana Fetches"}
description:
  zh: >
      拉 ProfilePage / Updates 原始对象、下封面图。
      
  en: >
      Fetch raw ProfilePage and Updates payloads plus the cover image.
      
revision: 50ff2ef3bc25b2aada8bc44a344d3d12c44bee09
updated_at: "2026-12-12T04:21:53.929Z"
fingerprint: pending
source:
  - path: "endfieldmodcontroller/moddownload/gamebanana.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.gamebanana.profile"
    description:
      zh: >
          拉 Mod 资料页。
          
      en: >
          Fetch the mod profile page.
          
---
