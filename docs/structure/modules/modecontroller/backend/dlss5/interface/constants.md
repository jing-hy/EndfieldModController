---
uid: d1a50101
id: modecontroller.backend.dlss5.interface.constants
parent: modecontroller.backend.dlss5.interface
tags: [dlss5]
name: {zh: "常量与压缩包异常", en: "Constants and Archive Error"}
description:
  zh: >
      URL 模板、上游仓库、运行库变体 tag 与架构对照、marker 文件名，以及把 zip 解包失败翻译成 OSError 子类的 ArchiveError。零 IO。
      
  en: >
      URL templates, upstream repos, runtime variant tags and architectures, marker file name, and ArchiveError that lets the domain catch unpack failures as OSError. No IO.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.504Z"
fingerprint: aee4272a4fcfc12d3765d08f41253e71b4269e16d165304cc7ac2b18f3f5fed8
source:
  - path: "endfieldmodcontroller/dlss5/constants.py"
    line: 1
    end_line: 44
apis:
  - protocol: rpc
    path: "dlss5.constants.ArchiveError"
    description:
      zh: >
          ArchiveError
          
      en: >
          ArchiveError
          
---
