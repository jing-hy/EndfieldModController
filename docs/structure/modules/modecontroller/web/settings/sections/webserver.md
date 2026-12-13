---
uid: ce07c1f4
id: modecontroller.web.settings.sections.webserver
parent: modecontroller.web.settings.sections
tags: [frontend]
name: {zh: "Web 服务分区", en: "Web server section"}
description:
  zh: >
      本机 Web 服务开关、端口与运行状态。
      
  en: >
      Local web service switch, port and status.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.036Z"
fingerprint: 4775a80a7b6d02aa0f519bb65b7f2f53f559a1140d125dcacee9d3ca35d318ed
source:
  - path: "frontend/src/components/settings/SettingsWebServerSection.vue"
apis:
  - protocol: rpc
    path: "settings.SettingsWebServerSection.values"
    description:
      zh: >
          组件入参 values。
          
      en: >
          Component prop values.
          
  - protocol: rpc
    path: "settings.SettingsWebServerSection.type"
    description:
      zh: >
          组件入参 type。
          
      en: >
          Component prop type.
          
  - protocol: rpc
    path: "settings.SettingsWebServerSection.default"
    description:
      zh: >
          组件入参 default。
          
      en: >
          Component prop default.
          
  - protocol: rpc
    path: "settings.SettingsWebServerSection.toggle"
    description:
      zh: >
          组件事件 toggle。
          
      en: >
          Component event toggle.
          
  - protocol: rpc
    path: "settings.SettingsWebServerSection.port"
    description:
      zh: >
          组件事件 port。
          
      en: >
          Component event port.
          
---
