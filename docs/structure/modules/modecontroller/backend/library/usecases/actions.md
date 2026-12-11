---
uid: e9ed4752
id: modecontroller.backend.library.usecases.actions
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "动作解析", en: "Action Parsing"}
description:
  zh: >
      从 ini 解析动作、条件、变量与分组标签。
      
  en: >
      从 ini 解析动作、条件、变量与分组标签。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.358Z"
fingerprint: ecb4f0de3e1837aaf2062d7e8ebe5dd6b808a22985c907b157786de7c143030d
source:
  - path: "endfieldmodcontroller/usecases/library/actions.py"
    line: 1
    end_line: 319
apis:
  - protocol: rpc
    path: "parse_mod_actions"
    description:
      zh: >
          对外接口 parse_mod_actions
          
      en: >
          Public entry parse_mod_actions
          
  - protocol: rpc
    path: "internal_marker_vars"
    description:
      zh: >
          对外接口 internal_marker_vars
          
      en: >
          Public entry internal_marker_vars
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.ini-parse
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.models
    label: {zh: "同层用例", en: "sibling use case"}
---
