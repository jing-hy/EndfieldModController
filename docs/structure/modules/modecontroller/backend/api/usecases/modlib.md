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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 4f63f98b9e3210a151827a1882f539fb2ff647b37aae5f1c3c90972f987db37f
source:
  - path: "endfieldmodcontroller/usecases/session/modlib.py"
    line: 1
    end_line: 425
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
