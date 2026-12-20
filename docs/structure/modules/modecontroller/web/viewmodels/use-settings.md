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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: f984550fca7bd33263fcd9e87261d3429a2cb5b76046e1ca893a5d7c11d834a4
source:
  - path: "frontend/src/viewmodels/useSettings.ts"
    line: 1
    end_line: 766
apis:
  - protocol: rpc
    path: "viewmodels.useSettings.useSettings"
    description:
      zh: >
          useSettings 的对外入口。
          
      en: >
          Public entry useSettings of Settings save flow.
          
deps:
  - kind: call
    to: modecontroller.web.domain.settings
    label: {zh: "调判断与归一", en: "Calls judgement"}
  - kind: call
    to: modecontroller.web.bridge
    label: {zh: "调后端", en: "Calls backend"}
---
