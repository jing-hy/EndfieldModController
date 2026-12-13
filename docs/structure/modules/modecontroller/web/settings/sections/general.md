---
uid: c9883ba5
id: modecontroller.web.settings.sections.general
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "通用分区", en: "General section"}
description:
  zh: >
      语言、启动行为、运行日志、ReShade 与 DLSS5（轻量版换文案）。
      
  en: >
      Language, launch behaviour, log retention.
      
revision: 8b71f154ec45a3a8694f338b95cf3a58683fcdd9
updated_at: "2026-12-13T08:14:19.404Z"
fingerprint: 2d8b9763c1ab9f979f2bf1ffdf3df352548cf4b0971c888ceb12fc0f0ebb7fcb
source:
  - path: "frontend/src/components/settings/SettingsGeneralSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsGeneralSection.values"
    description:
      zh: >
          组件入参 values。
          
      en: >
          Component prop values.
          
  - protocol: rpc
    path: "settings.SettingsGeneralSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsGeneralSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsGeneralSection.save"
    description:
      zh: >
          组件事件 save。
          
      en: >
          Component event save.
          
  - protocol: rpc
    path: "settings.SettingsGeneralSection.language"
    description:
      zh: >
          组件事件 language。
          
      en: >
          Component event language.
          
  - protocol: rpc
    path: "settings.SettingsGeneralSection.clear-logs"
    description:
      zh: >
          组件事件 clear-logs。
          
      en: >
          Component event clear-logs.
          
---
