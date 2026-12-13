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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.952Z"
fingerprint: c13472f2d67e783f8a0fbbc0162b63da4e9a6e8165089c3e56e60e98f524144c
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
