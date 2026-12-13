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
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T02:35:00.000Z"
fingerprint: a033ba700f7b82d48241f7504f4700a80ba25ce194ec8161596d883ed88de697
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
