---
uid: 65299b88
id: modecontroller.backend.sbm.interface.files
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "文件动作", en: "File Actions"}
description:
  zh: >
      复制、内容比对、只增不删的唯一备份、建目录、判定 loader proxy。
      
  en: >
      Copy, content comparison, unique never-overwrite backups, directory creation and loader-proxy detection.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.569Z"
fingerprint: 9a9dbd20b62a8046a659e7ac7c5749de66a531e723c9593be95cca6905ed6045
source:
  - path: "endfieldmodcontroller/sbm/files.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.files.same_content"
    description:
      zh: >
          两份文件内容是否一致。
          
      en: >
          Whether two files hold identical content.
          
  - protocol: rpc
    path: "sbm.files.backup_unique"
    description:
      zh: >
          留一份不覆盖的备份。
          
      en: >
          Keep a never-overwritten backup.
          
  - protocol: rpc
    path: "sbm.files.is_proxy"
    description:
      zh: >
          这份 DLL 是不是 loader proxy。
          
      en: >
          Whether this DLL is a loader proxy.
          
---
