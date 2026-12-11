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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.506Z"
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
