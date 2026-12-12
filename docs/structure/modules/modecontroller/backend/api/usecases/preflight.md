---
uid: 8ef01e55
id: modecontroller.backend.api.usecases.preflight
parent: modecontroller.backend.api.usecases
tags: [api]
name: {zh: "启动预检", en: "Launch Preflight"}
description:
  zh: >
      风险汇集、启动门禁顺序、注入守卫链（唯一顺序）。
      
  en: >
      风险汇集、启动门禁顺序、注入守卫链（唯一顺序）。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.607Z"
fingerprint: ee7f1e380d3f747dd53d1db993d7a6a3ae4c2c610c9e988b98416500f69fbd57
source:
  - path: "endfieldmodcontroller/usecases/session/preflight.py"
    line: 1
    end_line: 701
apis:
  - protocol: rpc
    path: "session.preflight.failure_text"
    description:
      zh: >
          对外接口 failure_text
          
      en: >
          Public entry failure_text
          
  - protocol: rpc
    path: "session.preflight.Risk"
    description:
      zh: >
          对外接口 Risk
          
      en: >
          Public entry Risk
          
  - protocol: rpc
    path: "session.preflight.risk_from_conflicts"
    description:
      zh: >
          对外接口 risk_from_conflicts
          
      en: >
          Public entry risk_from_conflicts
          
---
