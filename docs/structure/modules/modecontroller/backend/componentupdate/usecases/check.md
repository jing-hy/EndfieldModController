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
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.862Z"
fingerprint: 1477e1cb30eadf8339edc71e4730a312ac84952daeeefd8f94d6699b0204b75d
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
