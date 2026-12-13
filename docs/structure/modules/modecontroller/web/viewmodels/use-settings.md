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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:36.041Z"
fingerprint: 70f79881b50c91a792b7229ce64ca390200926df1a7d35449df224985663a090
source:
  - path: "frontend/src/viewmodels/useSettings.ts"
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
