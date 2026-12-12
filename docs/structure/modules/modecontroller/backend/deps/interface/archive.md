---
uid: 535281b1
id: modecontroller.backend.deps.interface.archive
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "解包", en: "Unpacking"}
description:
  zh: >
      zip/tar 走标准库，7z/rar 走外部解压器，容忍「非零退出但已解出内容」。
      
  en: >
      zip and tar via the standard library, 7z and rar via an external tool, tolerating a non-zero exit when content was already extracted.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.633Z"
fingerprint: 625a61f9b5a3bb6625562374b94089937ec4d04163749c6c18bb2221fa301823
source:
  - path: "endfieldmodcontroller/deps/archive.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.archive.extract_archive"
    description:
      zh: >
          解包到目标目录。
          
      en: >
          Unpack into the target directory.
          
---
