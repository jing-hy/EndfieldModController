---
uid: 219f068a
id: modecontroller.backend.library.longpath
parent: modecontroller.backend.library
name: {zh: "长路径支持", en: "Long Path Support"}
description:
  zh: >
      Windows 长路径（>260）支持：给路径加 \\?\ 前缀，并在解压前预判哪些条目会超长、怎么向用户解释。
      
  en: >
      Windows long-path (>260) support: prefixes paths with \\?\ and predicts before extraction which entries would overflow MAX_PATH.
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.354Z"
fingerprint: 6ecd295ad45e7685ca99bee2d71999809c548fbaceb0f7d096aa79e44c307dbf
source:
  - path: "endfieldmodcontroller/longpath.py"
    line: 1
    end_line: 114
apis:
  - protocol: rpc
    path: "extended"
    description:
      zh: >
          加长路径前缀
          
      en: >
          Apply the extended-path prefix
          
  - protocol: rpc
    path: "path_length"
    description:
      zh: >
          路径长度
          
      en: >
          Length of a path
          
  - protocol: rpc
    path: "is_too_long"
    description:
      zh: >
          是否超过上限
          
      en: >
          Whether it exceeds the limit
          
  - protocol: rpc
    path: "check_lengths"
    description:
      zh: >
          预判条目是否超长
          
      en: >
          Precheck archive entries
          
  - protocol: rpc
    path: "explain"
    description:
      zh: >
          把超长转成可照做的说明
          
      en: >
          Explain an overflow in actionable terms
          
---
