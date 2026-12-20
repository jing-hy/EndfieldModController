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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 4f320dc197545457bcb77dd3e08b4fe9205fed62877e2f16963fc53e25f1a8d5
source:
  - path: "frontend/src/domain/settings.ts"
    line: 1
    end_line: 651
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
