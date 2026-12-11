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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.489Z"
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
