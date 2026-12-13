---
uid: ece7ac31
id: modecontroller.backend.api.usecases.settings
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "设置保存", en: "Settings Save"}
description:
  zh: >
      校验 → 迁移 → 落盘 → 广播的唯一顺序。
      
  en: >
      校验 → 迁移 → 落盘 → 广播的唯一顺序。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.904Z"
fingerprint: 517ebb6290647c5758fdaf1b3ba15b60233910412f385e4b502df225c71bee7f
source:
  - path: "endfieldmodcontroller/usecases/session/settings.py"
    line: 1
    end_line: 159
apis:
  - protocol: rpc
    path: "session.settings.SavePlan"
    description:
      zh: >
          对外接口 SavePlan
          
      en: >
          Public entry SavePlan
          
  - protocol: rpc
    path: "session.settings.save_plan"
    description:
      zh: >
          对外接口 save_plan
          
      en: >
          Public entry save_plan
          
  - protocol: rpc
    path: "session.settings.ui_api_state"
    description:
      zh: >
          对外接口 ui_api_state
          
      en: >
          Public entry ui_api_state
          
---
