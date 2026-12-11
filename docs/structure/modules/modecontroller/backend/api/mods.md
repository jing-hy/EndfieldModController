---
uid: b1d0c002
id: modecontroller.backend.api.mods
parent: modecontroller.backend.api
tags: [api, mods]
name: {zh: "Mod 库操作", en: "Library Operations"}
description:
  zh: >
      从界面浏览与编辑库：重扫、取封面图、看详情、改角色归属或类型、移出库，以及列出已知角色与还在等确认的 Mod。
      
  en: >
      Browse and edit the library from the UI: rescan, fetch a mod's cover image, show its detail sheet, reassign its character or kind, remove it from the library, and list the characters the program knows plus those still waiting for confirmation.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.303Z"
fingerprint: e9f9bc02d03f968b29bbf87abf0bf9e42e7f7d7f7d62fb87a62ffc07029fc696
source:
  - path: "endfieldmodcontroller/api/mixins/mods.py"
    line: 1
    end_line: 500
apis:
  - protocol: rpc
    path: "scan"
    description:
      zh: >
          重扫库并返回当前页签要的 Mod 列表。
          
      en: >
          Rescan the library and return the mod list for the current tab.
          
  - protocol: rpc
    path: "get_mod_cover"
    description:
      zh: >
          把某个 Mod 的封面图给卡片。
          
      en: >
          Serve a mod's cover image to the card.
          
  - protocol: rpc
    path: "set_mod_character"
    description:
      zh: >
          改一个 Mod 的角色归属（写它的 meta 侧车文件）。
          
      en: >
          Reassign a mod's character (writes its meta sidecar).
          
  - protocol: rpc
    path: "set_mod_kind"
    description:
      zh: >
          在角色 Mod 与辅助 Mod 之间切换。
          
      en: >
          Flip a mod between character and assist.
          
  - protocol: rpc
    path: "delete_mod"
    description:
      zh: >
          把一个 Mod 移出库 —— **唯一**允许动库的入口（移进回收目录，可找回）。
          
      en: >
          Remove a mod from the library — the only path allowed to delete from it (moves to trash, recoverable).
          
  - protocol: rpc
    path: "apply_selection"
    description:
      zh: >
          把 Mod 库里的开关立刻同步进/出 EFMI 的 Mods 目录（复用 prepare；游戏在跑时提示用热重载）。
          
      en: >
          Push the library switches into the EFMI Mods folder right away (reuses prepare; hints hot-reload while the game runs).
          
deps:
  - kind: reference
    to: modecontroller.backend.library.mods.ini-parse
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.classify
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.mods.text
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.characters
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.scan
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.uservars
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.mods.ini-health
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.deps
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.actions
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.hotkeys
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.controller
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.launchcmd
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: reference
    to: modecontroller.backend.library.usecases.prepare
    label: {zh: "导入并使用", en: "Imports and uses"}
  - kind: call
    to: modecontroller.backend.api.launch
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.upkeep.modlib
    label: {zh: "调用其函数", en: "Calls its functions"}
---
