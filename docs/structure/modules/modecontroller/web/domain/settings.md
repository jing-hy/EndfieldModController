---
uid: 63df0b24
id: modecontroller.web.domain.settings
parent: modecontroller.web.domain
tags: [frontend]
name: {zh: "设置判断", en: "Settings judgement"}
description:
  zh: >
      分区表、取值归一、下载线路描述、后端结果翻成人话（纯函数）。
      
  en: >
      Sections, normalisation (pure).
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T02:35:00.000Z"
fingerprint: c48151993b0d6781ef8e4f58548bb0eed8f68ded527cdff244c64408071080e6
source:
  - path: "frontend/src/domain/settings.ts"
    line: 1
    end_line: 623
apis:
  - protocol: rpc
    path: "domain.settings.SETTINGS_SECTIONS"
    description:
      zh: >
          SETTINGS_SECTIONS 的对外入口。
          
      en: >
          Public entry SETTINGS_SECTIONS of Settings judgement.
          
  - protocol: rpc
    path: "domain.settings.isSettingsSection"
    description:
      zh: >
          isSettingsSection 的对外入口。
          
      en: >
          Public entry isSettingsSection of Settings judgement.
          
  - protocol: rpc
    path: "domain.settings.isLiteEdition"
    description:
      zh: >
          isLiteEdition 的对外入口。
          
      en: >
          Public entry isLiteEdition of Settings judgement.
          
  - protocol: rpc
    path: "domain.settings.usesBuiltinRuntime"
    description:
      zh: >
          usesBuiltinRuntime 的对外入口。
          
      en: >
          Public entry usesBuiltinRuntime of Settings judgement.
          
  - protocol: rpc
    path: "domain.settings.clampPort"
    description:
      zh: >
          clampPort 的对外入口。
          
      en: >
          Public entry clampPort of Settings judgement.
          
  - protocol: rpc
    path: "domain.settings.normalizeRetentionDays"
    description:
      zh: >
          normalizeRetentionDays 的对外入口。
          
      en: >
          Public entry normalizeRetentionDays of Settings judgement.
          
---
