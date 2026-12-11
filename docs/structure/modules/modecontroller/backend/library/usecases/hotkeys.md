---
uid: 20b43854
id: modecontroller.backend.library.usecases.hotkeys
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "热键分配", en: "Hotkey Allocation"}
description:
  zh: >
      F23 锁定、按选择打补丁与还原（顺序只在这里）。
      
  en: >
      F23 锁定、按选择打补丁与还原（顺序只在这里）。
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:04.016Z"
fingerprint: ed41b7757f416f9b0bf3da0c93147ff192b46ba51eea2d3b148178b27510bf2e
source:
  - path: "endfieldmodcontroller/usecases/library/hotkeys.py"
    line: 1
    end_line: 87
apis:
  - protocol: rpc
    path: "hotkey_for_mod"
    description:
      zh: >
          对外接口 hotkey_for_mod
          
      en: >
          Public entry hotkey_for_mod
          
  - protocol: rpc
    path: "patch_mod_hotkeys"
    description:
      zh: >
          对外接口 patch_mod_hotkeys
          
      en: >
          Public entry patch_mod_hotkeys
          
  - protocol: rpc
    path: "restore_mod_hotkeys"
    description:
      zh: >
          对外接口 restore_mod_hotkeys
          
      en: >
          Public entry restore_mod_hotkeys
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.ini-parse
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "接口层原语", en: "interface primitive"}
---
