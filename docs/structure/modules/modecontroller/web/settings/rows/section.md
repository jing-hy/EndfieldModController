---
uid: 2588787e
id: modecontroller.web.settings.rows.section
parent: modecontroller.web.settings.rows
tags: [frontend]
name: {zh: "分区外壳", en: "Section shell"}
description:
  zh: >
      统一组标题 + 锚点 #settings-section-<id>。
      
  en: >
      Section heading plus anchor id.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.013Z"
fingerprint: 5585ba53d78c61e0f699fd4a9467e12dfbf5d04daa9b4666ff33597bb854e2c5
source:
  - path: "frontend/src/components/settings/SettingsSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsSection.id"
    description:
      zh: >
          组件入参 id。
          
      en: >
          Component prop id.
          
  - protocol: rpc
    path: "settings.SettingsSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsSection.title"
    description:
      zh: >
          组件入参 title。
          
      en: >
          Component prop title.
          
---
