---
uid: 1d3864b4
id: modecontroller.backend.reshade.interface
parent: modecontroller.backend.reshade
tags: [reshade]
name: {zh: "接口层：怎么动手", en: "Interface Layer"}
description:
  zh: >
      只负责动手：文件与清单原语、外部布局、随包资产定位、官方安装包下载、常量名单。不判断该不该做。
      
  en: >
      Only acts: file and manifest primitives, external layout, bundled asset lookup, official installer download, constant lists. Never decides whether to act.
      
revision: 6e70e0b56e3ebd51f5ee81e6fd6dad2b02b05e70
updated_at: "2026-12-07T14:07:54.838Z"
fingerprint: pending
source: []
deps:
  - kind: reference
    to: modecontroller.backend.reshade.facade
    label: {zh: "被其组合", en: "Composed by the facade"}
---
