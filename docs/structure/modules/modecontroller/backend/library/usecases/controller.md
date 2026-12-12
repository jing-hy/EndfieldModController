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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.528Z"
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
