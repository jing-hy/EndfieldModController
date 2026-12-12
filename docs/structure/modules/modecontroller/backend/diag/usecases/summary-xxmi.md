---
uid: 5ef09323
id: modecontroller.backend.diag.usecases.summary-xxmi
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "证据摘要·XXMI", en: "XXMI Summary"}
description:
  zh: >
      注入链配置、它自己的注入现场、EFMI 字段。
      
  en: >
      注入链配置、它自己的注入现场、EFMI 字段。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.641Z"
fingerprint: 8b305814880caac4bc8941f68428f2b62c146ff06e3e63b248b92e796c44fd73
source:
  - path: "endfieldmodcontroller/usecases/diag/summary_xxmi.py"
    line: 1
    end_line: 175
apis:
  - protocol: rpc
    path: "xxmi_importer_fields"
    description:
      zh: >
          对外接口 xxmi_importer_fields
          
      en: >
          Public entry xxmi_importer_fields
          
  - protocol: rpc
    path: "xxmi_summary"
    description:
      zh: >
          对外接口 xxmi_summary
          
      en: >
          Public entry xxmi_summary
          
  - protocol: rpc
    path: "xxmi_injection_summary"
    description:
      zh: >
          对外接口 xxmi_injection_summary
          
      en: >
          Public entry xxmi_injection_summary
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
