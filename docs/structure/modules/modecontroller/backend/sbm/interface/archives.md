---
uid: f82d03c9
id: modecontroller.backend.sbm.interface.archives
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "压缩包解包", en: "Archive Unpacking"}
description:
  zh: >
      解压工具包并下钻到含管理器 exe 的那一层。
      
  en: >
      Unpacks a tool pack and descends to the folder holding the manager exe.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.569Z"
fingerprint: bdb6f93f58963d09f71a854ffcec758215ba37b3d6f8b420e6d709a0f65695ae
source:
  - path: "endfieldmodcontroller/sbm/archives.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.archives.extract"
    description:
      zh: >
          解压到目标目录。
          
      en: >
          Extract into the target directory.
          
  - protocol: rpc
    path: "sbm.archives.descend_to_manager"
    description:
      zh: >
          下钻到管理器所在层。
          
      en: >
          Descend to the manager folder.
          
---
