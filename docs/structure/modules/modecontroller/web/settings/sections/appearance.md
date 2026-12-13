---
uid: bfa8be1a
id: modecontroller.web.settings.sections.appearance
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "外观分区", en: "Appearance section"}
description:
  zh: >
      底色与强调色单选（带色块）、自定义背景与不透明度。
      
  en: >
      Base and accent themes, background image.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.035Z"
fingerprint: eadfe152556bfca1700b8a6f66dcb90507c5e7a4be7d3d35b8fd7d8ea80469c8
source:
  - path: "frontend/src/components/settings/SettingsAppearanceSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsAppearanceSection.values"
    description:
      zh: >
          组件入参 values。
          
      en: >
          Component prop values.
          
  - protocol: rpc
    path: "settings.SettingsAppearanceSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsAppearanceSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsAppearanceSection.save"
    description:
      zh: >
          组件事件 save。
          
      en: >
          Component event save.
          
  - protocol: rpc
    path: "settings.SettingsAppearanceSection.theme-base"
    description:
      zh: >
          组件事件 theme-base。
          
      en: >
          Component event theme-base.
          
  - protocol: rpc
    path: "settings.SettingsAppearanceSection.theme-accent"
    description:
      zh: >
          组件事件 theme-accent。
          
      en: >
          Component event theme-accent.
          
---
