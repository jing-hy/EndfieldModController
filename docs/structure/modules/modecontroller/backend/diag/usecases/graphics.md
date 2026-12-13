---
uid: 9aa93885
id: modecontroller.backend.diag.usecases.graphics
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "图形栈事实", en: "Graphics Stack"}
description:
  zh: >
      系统模块与游戏原版对照、驱动模块、进程内 NVIDIA 模块。
      
  en: >
      系统模块与游戏原版对照、驱动模块、进程内 NVIDIA 模块。
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.933Z"
fingerprint: 055f32a68a8815757261c5ae6a6b08a0825f5353f297ad1fba37d2930b3828bf
source:
  - path: "endfieldmodcontroller/usecases/diag/graphics.py"
    line: 1
    end_line: 82
apis:
  - protocol: rpc
    path: "file_facts_text"
    description:
      zh: >
          对外接口 file_facts_text
          
      en: >
          Public entry file_facts_text
          
  - protocol: rpc
    path: "graphics_stack_report"
    description:
      zh: >
          对外接口 graphics_stack_report
          
      en: >
          Public entry graphics_stack_report
          
deps:
  - kind: call
    to: modecontroller.backend.diag.iface.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
