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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.989Z"
fingerprint: be504fb3c0be1db0ad95f2df98503634a2e1e6b9d20df2222042345b654f8711
source:
  - path: "frontend/src/domain/settings.ts"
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
