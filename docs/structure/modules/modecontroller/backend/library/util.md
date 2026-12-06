---
uid: b1d0a001
id: modecontroller.backend.library.util
parent: modecontroller.backend.library
tags: [util]
name: {zh: "通用小工具", en: "Shared Helpers"}
description:
  zh: >
      库层到处用的小工具：容错文本读取、字符串 sha256、目录名清洗、TSV 单元格转义，以及由路径推出的稳定 id。
      
  en: >
      Tiny shared helpers used across the library layer: tolerant text read, sha256 of a string, folder-name sanitising, TSV cell escaping and stable ids derived from a path.
      
revision: 28a807994124ae5134bb0c9154f8f10b8084e2ab
updated_at: "2026-12-06T07:08:22.833Z"
fingerprint: 21f89453e9455c3f346d479ff11065ee3213b60bcfd7225bb631b640544a03df
source:
  - path: "endfieldmodcontroller/core.py"
    line: 77
    end_line: 87
  - path: "endfieldmodcontroller/core.py"
    line: 90
    end_line: 91
  - path: "endfieldmodcontroller/core.py"
    line: 94
    end_line: 104
  - path: "endfieldmodcontroller/core.py"
    line: 112
    end_line: 117
apis:
  - protocol: rpc
    path: "read_text"
    description:
      zh: >
          容错地读文本文件（文件缺失、编码不对都不抛），拿不到就给空串。
          
      en: >
          Read a text file tolerantly (missing file, bad encoding) instead of throwing.
          
  - protocol: rpc
    path: "sha256_text"
    description:
      zh: >
          字符串的稳定 hex 摘要，用于生成 id 与去重。
          
      en: >
          Stable hex digest of a string, used for ids and dedupe.
          
  - protocol: rpc
    path: "safe_name"
    description:
      zh: >
          把 Mod 名变成可作目录名的 token（`MC_` 前缀就是用它拼的）。
          
      en: >
          Turn a mod name into a folder-safe token (used for the MC_ prefix).
          
  - protocol: rpc
    path: "stable_id"
    description:
      zh: >
          由路径推出稳定 id，让同一个 Mod 每次都拿到同一个 id。
          
      en: >
          Derive a stable id from a path so the same mod keeps the same id.
          
---
