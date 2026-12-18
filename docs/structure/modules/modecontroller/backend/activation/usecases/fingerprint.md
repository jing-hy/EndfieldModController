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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.591Z"
fingerprint: 6b8db24b7ced2feac2228cba5be6cff06b784c181595db238d571f09cd5e34cb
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
