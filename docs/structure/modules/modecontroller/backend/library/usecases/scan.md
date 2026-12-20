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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 993692793c514167fc78e09ddc3da3d732b322ff5e3b85fdfc0f88e3d0a5e59b
source:
  - path: "endfieldmodcontroller/usecases/library/scan.py"
    line: 1
    end_line: 186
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
