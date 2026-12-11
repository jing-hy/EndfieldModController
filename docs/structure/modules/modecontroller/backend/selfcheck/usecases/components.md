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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.729Z"
fingerprint: d0d2fddbedec3e0129501d6eb746a1f6465beabf451616362bfbd59caf0fe829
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
