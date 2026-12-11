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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.318Z"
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
