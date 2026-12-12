---
uid: 690a6391
id: modecontroller.web.settings.rows.option
parent: modecontroller.web.settings.rows
tags: [frontend]
name: {zh: "单选行", en: "Option row"}
description:
  zh: >
      带色块或色点的单选项（底色 / 强调色 / 镜像源）。
      
  en: >
      Option row with swatch or dot.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.013Z"
fingerprint: 40b3f32efa19d8f7e6adfceaf29a4af3e6a8af11462f34f9b0676797c25deed1
source:
  - path: "frontend/src/components/settings/SettingsOptionRow.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsOptionRow.label"
    description:
      zh: >
          组件入参 label。
          
      en: >
          Component prop label.
          
  - protocol: rpc
    path: "settings.SettingsOptionRow.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsOptionRow.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsOptionRow.options"
    description:
      zh: >
          组件入参 options。
          
      en: >
          Component prop options.
          
---
