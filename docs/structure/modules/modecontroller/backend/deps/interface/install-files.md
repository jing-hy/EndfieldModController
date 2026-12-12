---
uid: 9b936d60
id: modecontroller.backend.deps.interface.install-files
parent: modecontroller.backend.deps.interface
tags: [refactor-v2]
name: {zh: "安全落位", en: "Safe Placement"}
description:
  zh: >
      清旧 + 解压或拷贝 + 写来源 marker；临时目录。
      
  en: >
      Clear the old copy, extract or copy, and write the source marker; also temp folders.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.512Z"
fingerprint: 05409e723680b8ada3375b7d7e1d97bff463e74873b51fececf97367c5ef5d39
source:
  - path: "endfieldmodcontroller/deps/install_files.py"
    line: 1
apis:
  - protocol: rpc
    path: "deps.install-files.install_from_archive"
    description:
      zh: >
          从压缩包落位。
          
      en: >
          Install from an archive.
          
---
