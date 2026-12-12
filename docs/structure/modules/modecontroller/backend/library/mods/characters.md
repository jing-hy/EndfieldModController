---
uid: c20eb7d6
id: modecontroller.backend.library.mods.characters
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "角色数据", en: "Character Data"}
description:
  zh: >
      读随包/运行时角色表，产出按长度降序的别名对；换表时清缓存。
      
  en: >
      读随包/运行时角色表，产出按长度降序的别名对；换表时清缓存。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.542Z"
fingerprint: fd57f484d794077a357f26fb698236fa4b5ee97d2f5db2a8b50dda2d5534c69c
source:
  - path: "endfieldmodcontroller/mods/characters.py"
    line: 1
    end_line: 145
apis:
  - protocol: rpc
    path: "set_characters_override"
    description:
      zh: >
          对外接口 set_characters_override
          
      en: >
          Public entry set_characters_override
          
  - protocol: rpc
    path: "current_table"
    description:
      zh: >
          对外接口 current_table
          
      en: >
          Public entry current_table
          
  - protocol: rpc
    path: "load_character_aliases"
    description:
      zh: >
          对外接口 load_character_aliases
          
      en: >
          Public entry load_character_aliases
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "同层原语", en: "sibling primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "同层原语", en: "sibling primitive"}
---
