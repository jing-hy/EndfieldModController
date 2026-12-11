---
uid: b12ba78f
id: modecontroller.backend.library.mods.ini-parse
parent: modecontroller.backend.library.mods
tags: [library]
name: {zh: "ini 解析", en: "Ini Parsing"}
description:
  zh: >
      段落切分、命名空间、常量声明、段落引用拼装。
      
  en: >
      段落切分、命名空间、常量声明、段落引用拼装。
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.355Z"
fingerprint: e42218191defb09c5c515afcc93364aee9ff4b55208c372dc109fe99d3508212
source:
  - path: "endfieldmodcontroller/mods/ini_parse.py"
    line: 1
    end_line: 154
apis:
  - protocol: rpc
    path: "IniSection"
    description:
      zh: >
          对外接口 IniSection
          
      en: >
          Public entry IniSection
          
  - protocol: rpc
    path: "ConstantDecl"
    description:
      zh: >
          对外接口 ConstantDecl
          
      en: >
          Public entry ConstantDecl
          
  - protocol: rpc
    path: "split_ini"
    description:
      zh: >
          对外接口 split_ini
          
      en: >
          Public entry split_ini
          
---
