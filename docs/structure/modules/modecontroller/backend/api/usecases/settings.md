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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.485Z"
fingerprint: a44af3290afbf56d4715e1620d83cef6adb4a5a0f184e29d8f7058df6a41d790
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
