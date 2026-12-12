---
uid: 3b515ee9
id: modecontroller.web.settings.rows.switch
parent: modecontroller.web.settings.rows
tags: [frontend]
name: {zh: "开关行", en: "Switch row"}
description:
  zh: >
      整行可点的开关行（标题 + 副标题 + 状态文字 + 开关）。
      
  en: >
      Clickable switch row.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.014Z"
fingerprint: 531198dba5f2e77d0044cd6503c25d00b0ea35d62f18f352ec0fd4ac595acb2c
source:
  - path: "frontend/src/components/settings/SettingsRowSwitch.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsRowSwitch.label"
    description:
      zh: >
          组件入参 label。
          
      en: >
          Component prop label.
          
  - protocol: rpc
    path: "settings.SettingsRowSwitch.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsRowSwitch.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsRowSwitch.hint"
    description:
      zh: >
          组件入参 hint。
          
      en: >
          Component prop hint.
          
---
