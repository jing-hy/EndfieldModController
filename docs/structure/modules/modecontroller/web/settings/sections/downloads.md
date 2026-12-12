---
uid: efdd9f03
id: modecontroller.web.settings.sections.downloads
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "下载分区", en: "Download section"}
description:
  zh: >
      代理、加速、线路、GitHub 镜像单选列表与线路状况。
      
  en: >
      Proxy, boost, lines, mirror list.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.015Z"
fingerprint: 1b4d1070763914a8a8b200974dda20b7ffc659c381fe352f316f39ad5177e3e9
source:
  - path: "frontend/src/components/settings/SettingsDownloadsSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsDownloadsSection.values"
    description:
      zh: >
          组件入参 values。
          
      en: >
          Component prop values.
          
  - protocol: rpc
    path: "settings.SettingsDownloadsSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsDownloadsSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsDownloadsSection.save"
    description:
      zh: >
          组件事件 save。
          
      en: >
          Component event save.
          
  - protocol: rpc
    path: "settings.SettingsDownloadsSection.pick-mirror"
    description:
      zh: >
          组件事件 pick-mirror。
          
      en: >
          Component event pick-mirror.
          
  - protocol: rpc
    path: "settings.SettingsDownloadsSection.clear-lines"
    description:
      zh: >
          组件事件 clear-lines。
          
      en: >
          Component event clear-lines.
          
---
