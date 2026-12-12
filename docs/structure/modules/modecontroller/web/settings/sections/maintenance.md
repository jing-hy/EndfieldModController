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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.016Z"
fingerprint: 1a27cc61d93cd611264300e1464586791f874de29e7d4da1917e15611aa56397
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
