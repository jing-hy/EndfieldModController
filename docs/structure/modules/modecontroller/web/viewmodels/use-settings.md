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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T07:51:37.504Z"
fingerprint: d52df6c1227a25b96e50bd38f2df8c91b7be382bda1cb905d534933a9c479668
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
