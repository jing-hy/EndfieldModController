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
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T07:51:43.400Z"
fingerprint: 4b6ebca08a2383ad04f8fd9042fcad5c7723dd84ac7a9f87fcec968e78f1f63a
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
