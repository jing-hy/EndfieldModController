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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.699Z"
fingerprint: 66a8905f4aa312325797c56423fa53ac82ba0ff8c3c071d31b3b5236f0896fdb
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
