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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.339Z"
fingerprint: 342b6418d5d25672c05dec2ad121ed8533bfb20a929c8edec525fd1e6cba4783
source:
  - path: "endfieldmodcontroller/usecases/library/characters.py"
    line: 1
    end_line: 227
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
