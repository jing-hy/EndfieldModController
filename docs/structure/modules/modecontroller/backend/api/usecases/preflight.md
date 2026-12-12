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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.641Z"
fingerprint: e74248a8078d8a7f4c19f6adc5a05e963fb313239429ccb9d277f3fceb443fa6
source:
  - path: "endfieldmodcontroller/usecases/session/preflight.py"
    line: 1
    end_line: 687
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
