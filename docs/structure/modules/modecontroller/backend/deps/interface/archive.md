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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.511Z"
fingerprint: 60b54e35993bd62c4345f4be017906e7430a3c5c98e866cc6d7b6b563cf1acce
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
