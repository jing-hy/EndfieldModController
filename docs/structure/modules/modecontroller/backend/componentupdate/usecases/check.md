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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.657Z"
fingerprint: e18b6c4d4bc6078e8cd429df52fa71f5a5a9876ce33ac126a0aa5addaf248dba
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
