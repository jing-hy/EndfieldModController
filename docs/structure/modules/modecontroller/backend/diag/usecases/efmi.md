---
uid: a18e3fdf
id: modecontroller.backend.diag.usecases.efmi
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "EFMI 状态", en: "EFMI State"}
description:
  zh: >
      user ini / staging / loader 三路独立兜底。
      
  en: >
      user ini / staging / loader 三路独立兜底。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.334Z"
fingerprint: bdb88204ec068d32665d54e5fb315c6e6e5d45c080c19f0019b4ffa1076d6dff
source:
  - path: "endfieldmodcontroller/usecases/diag/efmi.py"
    line: 1
    end_line: 161
apis:
  - protocol: rpc
    path: "log_efmi_state"
    description:
      zh: >
          对外接口 log_efmi_state
          
      en: >
          Public entry log_efmi_state
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.collect
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
