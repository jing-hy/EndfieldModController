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
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.865Z"
fingerprint: 3aa02a8a95d9b8e006c6f68b31e9d626defa918a197d3f3f39c6b9db5d9abbef
source:
  - path: "endfieldmodcontroller/usecases/selfcheck/components.py"
    line: 1
    end_line: 224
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
