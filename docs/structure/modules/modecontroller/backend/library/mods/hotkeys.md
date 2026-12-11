---
uid: f3f1baa2
id: modecontroller.backend.library.mods.hotkeys
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "热键改写原语", en: "Hotkey Rewrite Primitive"}
description:
  zh: >
      只做 ini 里 key 行的纯文本改写（判断在用例层）。
      
  en: >
      只做 ini 里 key 行的纯文本改写（判断在用例层）。
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.014Z"
fingerprint: 71d4ac6be52e582b460422c1b58daec5610227e0bc262f864dee68db17f9d7c9
source:
  - path: "endfieldmodcontroller/mods/hotkeys.py"
    line: 1
    end_line: 44
apis:
  - protocol: rpc
    path: "rewrite_key_lines"
    description:
      zh: >
          对外接口 rewrite_key_lines
          
      en: >
          Public entry rewrite_key_lines
          
---
