---
uid: 27f69347
id: modecontroller.backend.library.usecases.characters
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "角色识别", en: "Character Recognition"}
description:
  zh: >
      位置优先 + 长度优先的别名匹配，带 high/low/none 置信度与候选。
      
  en: >
      位置优先 + 长度优先的别名匹配，带 high/low/none 置信度与候选。
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 42e377eb21bdd5e53203ad46656c5e2d112d33bd544ca1ba6ed7fd7f06b862c4
source:
  - path: "endfieldmodcontroller/usecases/library/characters.py"
    line: 1
    end_line: 264
apis:
  - protocol: rpc
    path: "match_character"
    description:
      zh: >
          对外接口 match_character
          
      en: >
          Public entry match_character
          
  - protocol: rpc
    path: "match_character_detail"
    description:
      zh: >
          对外接口 match_character_detail
          
      en: >
          Public entry match_character_detail
          
  - protocol: rpc
    path: "guess_character"
    description:
      zh: >
          对外接口 guess_character
          
      en: >
          Public entry guess_character
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
