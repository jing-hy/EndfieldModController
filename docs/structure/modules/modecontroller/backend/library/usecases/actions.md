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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.952Z"
fingerprint: 00f4b761e2c9bec57e980e2641faa0c7a70a1e61457028815b2d3475a66a9472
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
