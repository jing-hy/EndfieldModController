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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.609Z"
fingerprint: f8ed8afb6f0b58c1486f6c37fa7f7574794724feb3e6a99fe131ef689ebe1a11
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
