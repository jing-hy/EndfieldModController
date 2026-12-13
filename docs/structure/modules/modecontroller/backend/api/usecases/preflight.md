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
      
revision: be1362ac7458d661e349e3c193dd5934136bb69f
updated_at: "2026-12-13T03:20:00.000Z"
fingerprint: 6ab1c35dd249b42b1bc1f63d45219f68c02b8c425193f0cf7148a2decd863220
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
