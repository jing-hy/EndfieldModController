---
uid: aae80de3
id: modecontroller.backend.componentupdate.usecases.batch
parent: modecontroller.backend.componentupdate.usecases
tags: [refactor-v2]
name: {zh: "一键更新全部", en: "Update Everything"}
description:
  zh: >
      四态判断（未装 / 可更新 / 跳过 / 已是最新）只写在这里，接口层只取数与报状态。
      
  en: >
      The four-state judgement (not installed, updatable, skipped, up to date) lives only here; the API layer just reads data and reports.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.656Z"
fingerprint: 68df43e0905aa39ed967407b82b0364b0bdecdfadc80ff808a4423ca1ec6b86d
source:
  - path: "endfieldmodcontroller/usecases/componentupdate/batch.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.batch.run_component_updates"
    description:
      zh: >
          一键更新编排。
          
      en: >
          Update-everything orchestration.
          
---
