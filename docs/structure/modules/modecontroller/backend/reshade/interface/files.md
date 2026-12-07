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
      
revision: 6e70e0b56e3ebd51f5ee81e6fd6dad2b02b05e70
updated_at: "2026-12-07T14:07:54.840Z"
fingerprint: ae4cfb3eec7d0ed3822260e1827b8609bb183bb0946b7aab4c292093484dbc19
source:
  - path: "endfieldmodcontroller/reshade/files.py"
    line: 1
    end_line: 127
apis: []
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
---
