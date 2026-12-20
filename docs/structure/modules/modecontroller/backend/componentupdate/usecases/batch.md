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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: f8f44fa3eb1428b50a2d19d0bd028194fe25bfde9086914bcf4fc88147b249fb
source:
  - path: "endfieldmodcontroller/usecases/componentupdate/batch.py"
    line: 1
    end_line: 161
apis:
  - protocol: rpc
    path: "componentupdate.batch.run_component_updates"
    description:
      zh: >
          一键更新编排。
          
      en: >
          Update-everything orchestration.
          
---
