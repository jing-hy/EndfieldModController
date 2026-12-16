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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-14T16:01:24.102Z"
fingerprint: e3478f406b1dbb8b97a7bd8086ab116d62d2c6849eb2ee2a398534faefb6cbea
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
