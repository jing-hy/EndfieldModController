---
uid: 95a13a9a
id: modecontroller.backend.api.usecases.modlib
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "Mod 条目编辑", en: "Mod Entry Editing"}
description:
  zh: >
      改名 / 分组 / 角色 / 封面 / 移除的判定。
      
  en: >
      改名 / 分组 / 角色 / 封面 / 移除的判定。
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.462Z"
fingerprint: 734e806f15788030fe14c421078182f532deb1bd8da5c00357894e7161ef2bce
source:
  - path: "endfieldmodcontroller/usecases/session/modlib.py"
    line: 1
    end_line: 418
apis:
  - protocol: rpc
    path: "session.modlib.mod_not_found"
    description:
      zh: >
          对外接口 mod_not_found
          
      en: >
          Public entry mod_not_found
          
  - protocol: rpc
    path: "session.modlib.meta_failed"
    description:
      zh: >
          对外接口 meta_failed
          
      en: >
          Public entry meta_failed
          
  - protocol: rpc
    path: "session.modlib.apply_selection_busy"
    description:
      zh: >
          对外接口 apply_selection_busy
          
      en: >
          Public entry apply_selection_busy
          
---
