---
uid: b1c0b003
id: modecontroller.backend.library
parent: modecontroller.backend
tags: [mods, parsing]
name: {zh: "Mod 库", en: "Mod Library"}
description:
  zh: >
      Mod 库本体：扫描扁平/分组/_deps 布局，解析 Mod 的 ini（命名空间、常量、动作、热键），从目录名与拼音别名匹配角色，归类 kind（角色/辅助/依赖/工具），指纹重复副本，接管热键，生成 controller.ini 与 actions.tsv，读写 d3dx_user.ini 变量，以及在不碰 shader 汇编的前提下清理 ini 控制流。
      
  en: >
      The mod library itself: scan flat/grouped/_deps layouts, parse mod inis (namespaces, constants, actions, hotkeys), match characters from folder names and pinyin aliases, classify kind (character/assist/dependency/tool), fingerprint duplicates, patch hotkeys, generate the controller ini/actions.tsv, read/write d3dx_user.ini variables, and sanitize ini control flow without touching shader assembly.
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.505Z"
fingerprint: 93a06e85f2a4bbfaf92c3951bc4fefd293515897385c7d6263bc71821425e6bf
source:
  - path: "endfieldmodcontroller/core.py"
    line: 1
    end_line: 2861
deps:
  - kind: reference
    to: modecontroller.backend.config
    label: {zh: "使用配置路径", en: "Uses config paths"}
  - kind: call
    to: modecontroller.backend.library.usecases.characters
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.data.hotkey-hints
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.usecases.classify
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.usecases.uservars
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.usecases.prepare
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.usecases.actions
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.usecases.controller
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.library.mods.ini-parse
    label: {zh: "调用其函数", en: "Calls its functions"}
---
