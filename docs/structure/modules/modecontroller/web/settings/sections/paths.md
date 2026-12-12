---
uid: b36c9f46
id: modecontroller.web.settings.sections.paths
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "路径分区", en: "Paths section"}
description:
  zh: >
      工作区 / 游戏与启动器 / 组件目录 / 运行目录四组路径。
      
  en: >
      Workspace, game, component and runtime paths.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.017Z"
fingerprint: a4b0201fdb8c28fa28b39a8502dbf54b8e840220fac763e08b773ca6eb2a8b48
source:
  - path: "frontend/src/components/settings/SettingsPathsSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsPathsSection.values"
    description:
      zh: >
          组件入参 values。
          
      en: >
          Component prop values.
          
  - protocol: rpc
    path: "settings.SettingsPathsSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsPathsSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsPathsSection.save"
    description:
      zh: >
          组件事件 save。
          
      en: >
          Component event save.
          
  - protocol: rpc
    path: "settings.SettingsPathsSection.browse"
    description:
      zh: >
          组件事件 browse。
          
      en: >
          Component event browse.
          
  - protocol: rpc
    path: "settings.SettingsPathsSection.act"
    description:
      zh: >
          组件事件 act。
          
      en: >
          Component event act.
          
---
