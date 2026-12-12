---
uid: 05c2f5d0
id: modecontroller.backend.reshade.interface.files
parent: modecontroller.backend.reshade.interface
tags: [reshade]
name: {zh: "文件与清单原语", en: "File & Manifest Primitives"}
description:
  zh: >
      读、写、复制、改名、删、列目录、算指纹、唯一备份名、清单 JSON 读写。四份清单共用同一套语义。
      
  en: >
      Read, write, copy, rename, delete, list, hash, unique backup names, manifest JSON. All four manifests share one semantic.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.812Z"
fingerprint: 10f29eadaae0efcd6fc071355030c45bab67970685f3e12a6ad2cda6767d86c2
source:
  - path: "endfieldmodcontroller/reshade/files.py"
    line: 1
    end_line: 127
apis:
  - protocol: rpc
    path: "reshade.files.is_file"
    description:
      zh: >
          is_file 的对外入口。
          
      en: >
          Public entry is_file of File & Manifest Primitives.
          
  - protocol: rpc
    path: "reshade.files.is_dir"
    description:
      zh: >
          is_dir 的对外入口。
          
      en: >
          Public entry is_dir of File & Manifest Primitives.
          
  - protocol: rpc
    path: "reshade.files.exists"
    description:
      zh: >
          exists 的对外入口。
          
      en: >
          Public entry exists of File & Manifest Primitives.
          
  - protocol: rpc
    path: "reshade.files.read_text"
    description:
      zh: >
          read_text 的对外入口。
          
      en: >
          Public entry read_text of File & Manifest Primitives.
          
  - protocol: rpc
    path: "reshade.files.read_bytes"
    description:
      zh: >
          read_bytes 的对外入口。
          
      en: >
          Public entry read_bytes of File & Manifest Primitives.
          
  - protocol: rpc
    path: "reshade.files.read_head"
    description:
      zh: >
          只读文件头 `limit` 字节（判"这 DLL 是谁的"时不必整份读进来）。
          
      en: >
          Public entry read_head of File & Manifest Primitives.
          
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
---
