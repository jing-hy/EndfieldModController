---
uid: 72cdd6ba
id: modecontroller.web.settings.rows.select
parent: modecontroller.web.settings.rows
tags: [frontend]
name: {zh: "下拉行", en: "Select row"}
description:
  zh: >
      下拉选择行，空白值有展示兜底。
      
  en: >
      Select row with display fallback.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.013Z"
fingerprint: a52bbef5e3fa2020050e3d221c3f18538e1734d49badab87c72e7a93da87239f
source:
  - path: "frontend/src/components/settings/SettingsRowSelect.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsRowSelect.label"
    description:
      zh: >
          组件入参 label。
          
      en: >
          Component prop label.
          
  - protocol: rpc
    path: "settings.SettingsRowSelect.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsRowSelect.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsRowSelect.hint"
    description:
      zh: >
          组件入参 hint。
          
      en: >
          Component prop hint.
          
---
