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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.336Z"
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
