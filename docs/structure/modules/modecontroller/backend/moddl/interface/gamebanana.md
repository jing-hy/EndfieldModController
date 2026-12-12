---
uid: 9c55a94c
id: modecontroller.backend.moddl.interface.gamebanana
parent: modecontroller.backend.moddl.interface
tags: [refactor-v2]
name: {zh: "香蕉网取数", en: "GameBanana Fetches"}
description:
  zh: >
      拉 ProfilePage / Updates 原始对象、下封面图。
      
  en: >
      Fetch raw ProfilePage and Updates payloads plus the cover image.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.775Z"
fingerprint: 4fa7ac8a8daf7150b9ecfc36ed1f895dee99053ca9860e7e011d226fb6bff91c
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
