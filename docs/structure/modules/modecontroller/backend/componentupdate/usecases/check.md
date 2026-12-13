---
uid: 2eff73eb
id: modecontroller.backend.componentupdate.usecases.check
parent: modecontroller.backend.componentupdate.usecases
tags: [refactor-v2]
name: {zh: "检查更新", en: "Update Check"}
description:
  zh: >
      每题一段、单项失败不拖垮整体，错误原样收集。
      
  en: >
      One section per component; a single failure does not sink the rest and errors are collected verbatim.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.920Z"
fingerprint: fd261dee96fc1865b64d9ac74c729e2984145686a811e4d4ae133caea270d26f
source:
  - path: "endfieldmodcontroller/usecases/componentupdate/check.py"
    line: 1
apis:
  - protocol: rpc
    path: "componentupdate.check.check_updates"
    description:
      zh: >
          检查各组件更新。
          
      en: >
          Check component updates.
          
---
