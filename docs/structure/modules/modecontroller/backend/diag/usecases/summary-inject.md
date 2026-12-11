---
uid: a1287f67
id: modecontroller.backend.diag.usecases.summary-inject
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "证据摘要·注入", en: "Injection Summary"}
description:
  zh: >
      游戏目录注入、NGX 消费者、缺哪个 DLL、注入时间线。
      
  en: >
      游戏目录注入、NGX 消费者、缺哪个 DLL、注入时间线。
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.491Z"
fingerprint: df5faee63e27086e9359bacd8b7ca603fb143be9ef84ca7b041fb277dd0b557b
source:
  - path: "endfieldmodcontroller/usecases/diag/summary_inject.py"
    line: 1
    end_line: 204
apis:
  - protocol: rpc
    path: "game_injection_summary"
    description:
      zh: >
          对外接口 game_injection_summary
          
      en: >
          Public entry game_injection_summary
          
  - protocol: rpc
    path: "ngx_consumer_summary"
    description:
      zh: >
          对外接口 ngx_consumer_summary
          
      en: >
          Public entry ngx_consumer_summary
          
  - protocol: rpc
    path: "pe_deps_summary"
    description:
      zh: >
          对外接口 pe_deps_summary
          
      en: >
          Public entry pe_deps_summary
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
