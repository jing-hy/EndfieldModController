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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.950Z"
fingerprint: f9740f03da085727f8ea60ae06462f63a3a9276e96d23088d449caec41c53ddb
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
