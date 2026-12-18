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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.756Z"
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
