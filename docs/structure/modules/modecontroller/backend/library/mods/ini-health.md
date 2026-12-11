---
uid: 48a765ff
id: modecontroller.backend.library.mods.ini-health
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "ini 体检", en: "Ini Health"}
description:
  zh: >
      控制流清洗与 ASM 条件平衡检查。
      
  en: >
      控制流清洗与 ASM 条件平衡检查。
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.718Z"
fingerprint: a12ab2480f57b7a15f8695177e71893175f76be32e0e36c95fd2880bed19a6c0
source:
  - path: "endfieldmodcontroller/mods/ini_health.py"
    line: 1
    end_line: 135
apis:
  - protocol: rpc
    path: "sanitize_ini_control_flow"
    description:
      zh: >
          对外接口 sanitize_ini_control_flow
          
      en: >
          Public entry sanitize_ini_control_flow
          
  - protocol: rpc
    path: "ini_asm_if_unbalanced"
    description:
      zh: >
          对外接口 ini_asm_if_unbalanced
          
      en: >
          Public entry ini_asm_if_unbalanced
          
  - protocol: rpc
    path: "find_unbalanced_asm_inis"
    description:
      zh: >
          对外接口 find_unbalanced_asm_inis
          
      en: >
          Public entry find_unbalanced_asm_inis
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "同层原语", en: "sibling primitive"}
---
