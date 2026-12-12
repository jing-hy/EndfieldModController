---
uid: 536e3e1c
id: modecontroller.backend.library.usecases.touch-mod
parent: modecontroller.backend.library.usecases
tags: [refactor-v2]
name: {zh: "触摸 Mod 归一与收编", en: "Touch Mod Normalisation"}
description:
  zh: >
      识别库里的触摸形变 Mod → 缺 sidecar 补 kind/子类/显示名/版本号 → 老版本载荷或旧 Mods 副本无网络收编进库；全程不联网。
      
  en: >
      Recognise the touch mod in the library, fill in missing sidecar fields (kind, group, display name, version) and adopt legacy local copies without touching the network.
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:23.139Z"
fingerprint: 720efab999a015040a1866d5ae99df93c935decccceba774fca5b668e249be0c
source:
  - path: "endfieldmodcontroller/usecases/library/touch_mod.py"
    line: 1
apis:
  - protocol: rpc
    path: "library.touch-mod.ensure_in_library"
    description:
      zh: >
          库里没有就补 sidecar / 收编旧副本。
          
      en: >
          Normalise or adopt it in the library.
          
  - protocol: rpc
    path: "library.touch-mod.status"
    description:
      zh: >
          只读识别结果。
          
      en: >
          Read-only recognition result.
          
---
