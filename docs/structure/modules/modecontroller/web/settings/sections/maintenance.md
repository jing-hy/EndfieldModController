---
uid: e79dadc2
id: modecontroller.web.settings.sections.maintenance
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "维护分区", en: "Maintenance section"}
description:
  zh: >
      运行状态、维护操作（还原游戏本体等）、组件与诊断。
      
  en: >
      Status, maintenance actions, diagnostics.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.279Z"
fingerprint: cbeff4e036322aff5e8ecfff28fe6b1ff8365f687032a502337510d3bf6d30b6
source:
  - path: "frontend/src/components/settings/SettingsMaintenanceSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsMaintenanceSection.values"
    description:
      zh: >
          组件入参 values。
          
      en: >
          Component prop values.
          
  - protocol: rpc
    path: "settings.SettingsMaintenanceSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsMaintenanceSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsMaintenanceSection.save"
    description:
      zh: >
          组件事件 save。
          
      en: >
          Component event save.
          
  - protocol: rpc
    path: "settings.SettingsMaintenanceSection.act"
    description:
      zh: >
          组件事件 act。
          
      en: >
          Component event act.
          
---
