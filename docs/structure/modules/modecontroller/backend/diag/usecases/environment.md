---
uid: 40be52a8
id: modecontroller.backend.diag.usecases.environment
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "环境报告", en: "Environment Report"}
description:
  zh: >
      事件日志/反作弊/安全软件/驱动/转储/版本/进程。
      
  en: >
      事件日志/反作弊/安全软件/驱动/转储/版本/进程。
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.996Z"
fingerprint: aa2c6c4787bc829e422b694038c7b27685007339251c3ac76377cb104eabbe58
source:
  - path: "endfieldmodcontroller/usecases/diag/environment.py"
    line: 1
    end_line: 279
apis:
  - protocol: rpc
    path: "collect_environment_report"
    description:
      zh: >
          对外接口 collect_environment_report
          
      en: >
          Public entry collect_environment_report
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
