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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.306Z"
fingerprint: ffeedf4d94ab7fd5eccc8f1383b9164d14ddcf0dcd90a50aa487384ad3d5a750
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
