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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.700Z"
fingerprint: d52cf1d2f97a67d36415cf66caeb8e10fc3d8c827d3dcffc7bc8c8488c22e261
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
