---
uid: 50193c3d
id: modecontroller.web.viewmodels.use-settings
parent: modecontroller.web.viewmodels
tags: [frontend]
name: {zh: "设置保存编排", en: "Settings save flow"}
description:
  zh: >
      保存顺序唯一（写值 → 单键落盘 → 600ms 合并同步 → 提示）、长任务与探针。
      
  en: >
      Single save pipeline plus probes.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:09:25.279Z"
fingerprint: be6b2a9e871fb311fde3cfb2883381d5dbc561da20fdeb70804c53fc6ab08201
source:
  - path: "frontend/src/viewmodels/useSettings.ts"
apis: []
deps:
  - kind: call
    to: modecontroller.web.domain.settings
    label: {zh: "调判断与归一", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
