---
uid: f51854a9
id: modecontroller.backend.activation.usecases.fingerprint
parent: modecontroller.backend.activation.usecases
tags: [activation]
name: {zh: "双指纹与指纹表", en: "Dual Fingerprints"}
description:
  zh: >
      源指纹与产物指纹都记，两边都与上次一致才跳过复制；表放在 staging 之外，读不到就当没记录。
      
  en: >
      源指纹与产物指纹都记，两边都与上次一致才跳过复制；表放在 staging 之外，读不到就当没记录。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.602Z"
fingerprint: 7452dda6091466b7dc67caf16087b7c315702a80a001ad1ed450bf853fe40f5d
source:
  - path: "endfieldmodcontroller/usecases/activation/fingerprint.py"
apis:
  - protocol: rpc
    path: "activation.stage_fingerprint"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.usecases.ports
    label: {zh: "调用", en: "Calls"}
---
