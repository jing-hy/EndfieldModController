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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.513Z"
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
