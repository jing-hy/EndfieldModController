---
uid: 4be3073f
id: modecontroller.backend.diag.usecases.xxmi-config
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "XXMI 配置", en: "XXMI Config"}
description:
  zh: >
      脱敏副本、另一份 XXMI 的定位。
      
  en: >
      脱敏副本、另一份 XXMI 的定位。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.491Z"
fingerprint: 128156df702f2b6cfdbf3d468da6b1b1cc7dd049f7a1b17ec9f5c85f339726ad
source:
  - path: "endfieldmodcontroller/usecases/diag/xxmi_config.py"
    line: 1
    end_line: 72
apis:
  - protocol: rpc
    path: "sanitized_xxmi_config"
    description:
      zh: >
          对外接口 sanitized_xxmi_config
          
      en: >
          Public entry sanitized_xxmi_config
          
  - protocol: rpc
    path: "external_xxmi_launcher"
    description:
      zh: >
          对外接口 external_xxmi_launcher
          
      en: >
          Public entry external_xxmi_launcher
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
