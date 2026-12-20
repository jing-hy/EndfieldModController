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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 15fa4bfab0bb877e04e842454bee76de8bee466c52190511fc2e25a0e7f69fcf
source:
  - path: "frontend/src/components/settings/SettingsMaintenanceSection.vue"
    line: 1
    end_line: 100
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
