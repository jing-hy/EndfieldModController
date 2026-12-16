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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T16:28:20.257Z"
fingerprint: 5fd92f822b3500e137a050408e2fad17d11f5184e4aab36d058658ef45d57f93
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
