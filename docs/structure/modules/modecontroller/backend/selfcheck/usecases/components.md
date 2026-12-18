---
uid: 9854ea00
id: modecontroller.backend.selfcheck.usecases.components
parent: modecontroller.backend.selfcheck.usecases
tags: [selfcheck]
name: {zh: "组件自检", en: "Component Checks"}
description:
  zh: >
      Poser / 乳摇 / Jiggle / 控制器 的状态自检。
      
  en: >
      Poser / 乳摇 / Jiggle / 控制器 的状态自检。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:10:25.256Z"
fingerprint: d1b4ee26ae089682269540a0471a6b1e5b6eaaa2b260cbee9d66b9f1797563b5
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/components.py"
    line: 1
    end_line: 197
apis:
  - protocol: rpc
    path: "selfcheck.components.checkcontroller"
    description:
      zh: >
          对外接口 check_controller
          
      en: >
          Public entry check_controller
          
  - protocol: rpc
    path: "selfcheck.components.checkposer"
    description:
      zh: >
          对外接口 check_poser
          
      en: >
          Public entry check_poser
          
  - protocol: rpc
    path: "selfcheck.components.checksecondarymotion"
    description:
      zh: >
          对外接口 check_secondary_motion
          
      en: >
          Public entry check_secondary_motion
          
deps:
  - kind: call
    to: modecontroller.backend.selfcheck.usecases.report
    label: {zh: "同层用例", en: "sibling use case"}
---
