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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: c9c182764f83341ddf11dbedeba70ed227270ea1371f959e622426e80e0c2e84
source:
  - path: "frontend/src/components/settings/SettingsPathsSection.vue"
    line: 1
    end_line: 195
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
