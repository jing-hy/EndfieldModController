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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.721Z"
fingerprint: 1349b547c3d03b4e72f28e6283e31fb8c72c6324f0009fb97153a71abc0b9990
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
