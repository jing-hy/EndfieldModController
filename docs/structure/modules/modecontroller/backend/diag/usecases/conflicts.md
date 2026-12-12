---
uid: 518b5424
id: modecontroller.backend.diag.usecases.conflicts
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "启动冲突", en: "Launch Conflicts"}
description:
  zh: >
      自检冲突结论落盘与读回。
      
  en: >
      自检冲突结论落盘与读回。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.517Z"
fingerprint: 1e1039e45390a5874a18a79097f98dd8716ad193f0fe36cdb46c4a24eb96fbba
source:
  - path: "endfieldmodcontroller/usecases/diag/conflicts.py"
    line: 1
    end_line: 54
apis:
  - protocol: rpc
    path: "record_mod_conflicts"
    description:
      zh: >
          对外接口 record_mod_conflicts
          
      en: >
          Public entry record_mod_conflicts
          
  - protocol: rpc
    path: "read_mod_conflicts"
    description:
      zh: >
          对外接口 read_mod_conflicts
          
      en: >
          Public entry read_mod_conflicts
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
