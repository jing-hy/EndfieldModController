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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T16:28:20.257Z"
fingerprint: 3b1917242aba995a8010ea8a954e50e197be629e8a32ca2023019924b32fb65a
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
