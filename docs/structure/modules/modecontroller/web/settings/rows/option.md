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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.035Z"
fingerprint: ea10e364753f57b95cec36e2dc0a8a7c418e098dd928ebb7b49cc237e03e6572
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
