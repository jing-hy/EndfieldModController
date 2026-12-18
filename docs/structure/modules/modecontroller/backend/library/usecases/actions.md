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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.757Z"
fingerprint: 4b98e076b58c3f04a35a24e1c9444b520260f4e3d6926ab28b2d16bf56405622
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
