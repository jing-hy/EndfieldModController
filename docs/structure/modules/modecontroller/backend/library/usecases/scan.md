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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.666Z"
fingerprint: 8a2d6f192f54084d8dbd1cb31f385ed4d670687a1300f5407e475d4d011d962f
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
