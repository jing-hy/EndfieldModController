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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.506Z"
fingerprint: e9bf182180c452bf62a659dee0a5121bd52046ecb33fb4466d1b8d125f44f9a2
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
