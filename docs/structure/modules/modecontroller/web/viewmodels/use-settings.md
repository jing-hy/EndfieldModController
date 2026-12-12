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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:33.033Z"
fingerprint: baa3dcf9660134a625f2c44eadcc99f5346ea7a92fa2d7ac321bb7600bd527e5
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
