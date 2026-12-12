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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:13.552Z"
fingerprint: 53e640d49f8f7212b34fcc6e0918c57b1a02844ccb84a1cfe64307bab68e2906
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
