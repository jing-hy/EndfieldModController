---
uid: 6e1c1fbf
id: modecontroller.backend.library.usecases.controller
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "控制器生成", en: "Controller Generation"}
description:
  zh: >
      controller.ini + actions.tsv + lint 的唯一生成顺序。
      
  en: >
      controller.ini + actions.tsv + lint 的唯一生成顺序。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.356Z"
fingerprint: ce25328bb01e8de01e79154d21ef08efdd4595eb5d14ee2ace51892c055d3f54
source:
  - path: "endfieldmodcontroller/usecases/library/controller.py"
    line: 1
    end_line: 246
apis:
  - protocol: rpc
    path: "generate_controller_mod"
    description:
      zh: >
          对外接口 generate_controller_mod
          
      en: >
          Public entry generate_controller_mod
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.classify
    label: {zh: "同层用例", en: "sibling use case"}
---
