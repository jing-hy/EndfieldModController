---
uid: b9c986d3
id: modecontroller.backend.deps.interface.tools-7z
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "解压器查找", en: "Archive Tool Lookup"}
description:
  zh: >
      项目内 7-Zip 优先、PATH 兜底、System32 bsdtar 只认那一个位置。
      
  en: >
      Prefer the bundled 7-Zip, fall back to PATH, and accept only System32's bsdtar.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.635Z"
fingerprint: c2c81388bae0df8374bfa1b5d8331249f1bf7abdd3b7279e6404c123135aefff
source:
  - path: "endfieldmodcontroller/deps/tools_7z.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.tools-7z.find_archive_tool"
    description:
      zh: >
          找能解 7z/rar 的工具。
          
      en: >
          Find a tool that can unpack 7z and rar.
          
---
