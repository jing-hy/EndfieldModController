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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.483Z"
fingerprint: 82847b56caa060cd9c48d7a55f95daba1c2b98c27470f30017fa47ad9d896961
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
