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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: c361b1bfad35e2e91cd0ed9d5861f4d153b7f62db3cf1edf50f6d35be5b8d437
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/components.py"
    line: 1
    end_line: 233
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
