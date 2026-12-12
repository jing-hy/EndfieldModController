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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.690Z"
fingerprint: 18a1c2e5f417b5a0766b12f2bca69d88db935893a94199080908e22314a2301f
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
