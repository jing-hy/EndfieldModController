---
uid: 0a9be496
id: modecontroller.backend.library.mods.files
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "文件与封面", en: "Files and Covers"}
description:
  zh: >
      目录遍历、图片识别、封面挑选、Mod 指纹、路径守卫。
      
  en: >
      目录遍历、图片识别、封面挑选、Mod 指纹、路径守卫。
      
revision: 2d840498ead029240c7d525a105b86e3b07d9c45
updated_at: "2026-12-12T03:08:29.864Z"
fingerprint: 4a08e589c3ddf7239187b8c4945ae04a79cb8c1a34cd0daac553984640d296b7
source:
  - path: "endfieldmodcontroller/mods/files.py"
    line: 1
    end_line: 307
apis:
  - protocol: rpc
    path: "PathGuard"
    description:
      zh: >
          对外接口 PathGuard
          
      en: >
          Public entry PathGuard
          
  - protocol: rpc
    path: "has_any_ini"
    description:
      zh: >
          对外接口 has_any_ini
          
      en: >
          Public entry has_any_ini
          
  - protocol: rpc
    path: "direct_ini"
    description:
      zh: >
          对外接口 direct_ini
          
      en: >
          Public entry direct_ini
          
deps:
  - kind: call
    to: modecontroller.backend.library.mods.constants
    label: {zh: "同层原语", en: "sibling primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.errors
    label: {zh: "同层原语", en: "sibling primitive"}
  - kind: call
    to: modecontroller.backend.library.mods.text
    label: {zh: "同层原语", en: "sibling primitive"}
---
