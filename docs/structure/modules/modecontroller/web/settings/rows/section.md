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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.035Z"
fingerprint: fdbc6ccb750914dc9f418dfe2cd2f944e274fe50ec10a8970240458abd17d4c5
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
