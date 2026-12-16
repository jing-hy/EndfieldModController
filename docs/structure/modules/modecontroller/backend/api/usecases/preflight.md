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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-14T16:01:24.101Z"
fingerprint: 7b17df1ee37fec65a7368474cc9325a295731ed499c065f7a0279eed4d36b962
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
