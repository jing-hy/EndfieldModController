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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.754Z"
fingerprint: 281f4ebdf4470abc11309313ec08924ae254912437be892cf13f72f51de0d072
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
