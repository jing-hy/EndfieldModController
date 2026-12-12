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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.768Z"
fingerprint: aebf064bfd0b4c94a783da064b464ebe97b0fecef12e36ca5e5e0d133eee3a2b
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
