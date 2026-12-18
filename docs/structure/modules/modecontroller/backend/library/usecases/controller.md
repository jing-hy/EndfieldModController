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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.753Z"
fingerprint: e8a18b09a3977a9e6335dd4c81ad58a946e057f2c77150f874644665de8fc241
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
