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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.279Z"
fingerprint: 25e00ce8cb7119ee10f15da18c2a99a6d26c57e06165e8fbcb76e7efcce1165f
source:
  - path: "frontend/src/components/settings/SettingsPathsSection.vue"
    line: 1
    end_line: 136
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
