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
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T07:51:43.400Z"
fingerprint: bb24fc50f5800995cc95d503fca1df001b2faf25cc775b756c0d98bf1793a424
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
