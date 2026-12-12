---
uid: c7a1d004
id: modecontroller.backend.game.clean.interface.files
parent: modecontroller.backend.game.clean.interface
tags: [clean]
name: {zh: "文件与清单原语", en: "File & Manifest Primitives"}
description:
  zh: >
      读、写、复制、移走、列目录、算指纹、取唯一目录名、清单 JSON 读写。哈希与清单读写统一走 fsutil，不再各写一份。
      
  en: >
      Read, write, copy, move aside, list, hash, unique sibling names, manifest JSON. Hashing and manifests go through fsutil instead of private copies.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.511Z"
fingerprint: 9a985dd6c53c8e6512222f190aa27b067ef0edcb3225ebea510dbf5bbf6f5e92
source:
  - path: "endfieldmodcontroller/gameclean/files.py"
    line: 1
    end_line: 142
apis: []
deps:
  - kind: call
    to: modecontroller.backend.config.fsutil
    label: {zh: "调用其函数", en: "Calls its functions"}
---
