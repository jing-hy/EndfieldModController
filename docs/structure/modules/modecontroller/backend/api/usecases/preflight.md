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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: e8c8ff3353f81e8ea297441ea4ef6c3e25ed177dc2cac6319f9b5fb09dce7952
source:
  - path: "endfieldmodcontroller/usecases/session/preflight.py"
    line: 1
    end_line: 698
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
