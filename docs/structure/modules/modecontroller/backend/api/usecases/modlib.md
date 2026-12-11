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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.982Z"
fingerprint: 6c7a936822d075a63b41e240845964291571cdf759aa4c2eb33230684344b5d6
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
