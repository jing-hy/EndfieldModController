---
uid: 725d65b7
id: modecontroller.backend.library.usecases.scan
parent: modecontroller.backend.library.usecases
tags: [library]
name: {zh: "库扫描", en: "Library Scan"}
description:
  zh: >
      遍历库把目录变成 Mod 条目：三种布局、穿透单层包裹、按指纹标重复。
      
  en: >
      遍历库把目录变成 Mod 条目：三种布局、穿透单层包裹、按指纹标重复。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.754Z"
fingerprint: 4275f042e25dc139b887123923e15ea8c5ab0d54ae4b295ce9a4b92ce706c79f
source:
  - path: "endfieldmodcontroller/usecases/library/scan.py"
    line: 1
    end_line: 172
apis:
  - protocol: rpc
    path: "scan_library"
    description:
      zh: >
          对外接口 scan_library
          
      en: >
          Public entry scan_library
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "接口层原语", en: "interface primitive"}
  - kind: call
    to: modecontroller.backend.library.usecases.actions
    label: {zh: "同层用例", en: "sibling use case"}
---
