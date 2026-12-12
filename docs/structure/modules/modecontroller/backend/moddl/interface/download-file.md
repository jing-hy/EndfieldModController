---
uid: 86883bb5
id: modecontroller.backend.moddl.interface.download-file
parent: modecontroller.backend.moddl.interface
state: planned
tags: [refactor-v2]
name: {zh: "落盘下载", en: "On-disk Download"}
description:
  zh: >
      照传用户档位与取消，失败/卡死按既有口径清理续传产物。
      
  en: >
      Pass the user's policy and cancel through; clean partial downloads on failure or stall.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.549Z"
fingerprint: aade7f45d4569dbd40e386b111cca684dc486328b3bac0e65e4847c415f9d0d6
source:
  - path: "endfieldmodcontroller/moddownload/download_file.py"
    line: 1
apis:
  - protocol: rpc
    path: "moddl.download-file.download"
    description:
      zh: >
          落盘下载。
          
      en: >
          Download to disk.
          
---
