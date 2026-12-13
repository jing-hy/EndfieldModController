---
uid: c7a1d004
id: modecontroller.backend.gameclean.interface.files
parent: modecontroller.backend.gameclean.interface
tags: [clean]
name: {zh: "文件与清单原语", en: "File & Manifest Primitives"}
description:
  zh: >
      读、写、复制、移走、列目录、算指纹、取唯一目录名、清单 JSON 读写。哈希与清单读写统一走 fsutil，不再各写一份。
      
  en: >
      Read, write, copy, move aside, list, hash, unique sibling names, manifest JSON. Hashing and manifests go through fsutil instead of private copies.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.943Z"
fingerprint: 9300c6560682738c03092501d3bc5ca054dfd37a0fdae0c0292e92817ab0cdcd
source:
  - path: "endfieldmodcontroller/gameclean/files.py"
    line: 1
    end_line: 142
apis:
  - protocol: rpc
    path: "gameclean.files.sha256"
    description:
      zh: >
          这个文件的指纹；**读不到返回空串**（调用方据此判断"没比成"，不抛异常）。
          
      en: >
          Public entry sha256 of File & Manifest Primitives.
          
  - protocol: rpc
    path: "gameclean.files.is_file"
    description:
      zh: >
          is_file 的对外入口。
          
      en: >
          Public entry is_file of File & Manifest Primitives.
          
  - protocol: rpc
    path: "gameclean.files.is_dir"
    description:
      zh: >
          is_dir 的对外入口。
          
      en: >
          Public entry is_dir of File & Manifest Primitives.
          
  - protocol: rpc
    path: "gameclean.files.exists"
    description:
      zh: >
          exists 的对外入口。
          
      en: >
          Public entry exists of File & Manifest Primitives.
          
  - protocol: rpc
    path: "gameclean.files.stat_size"
    description:
      zh: >
          stat_size 的对外入口。
          
      en: >
          Public entry stat_size of File & Manifest Primitives.
          
  - protocol: rpc
    path: "gameclean.files.dir_size"
    description:
      zh: >
          目录树下所有文件的字节数（只统计文件，空目录算 0）。
          
      en: >
          Public entry dir_size of File & Manifest Primitives.
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
---
