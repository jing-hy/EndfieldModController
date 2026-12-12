---
uid: c0719cd8
id: modecontroller.backend.sbm.interface.procs
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "进程动作", en: "Process Actions"}
description:
  zh: >
      以分离方式拉起乳摇管理器。
      
  en: >
      Launch the manager as a detached process.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.570Z"
fingerprint: e907f2df858dba8dfc53f24e124ea6d56013e9ef514d2357bbcc64dc97bacc9c
source:
  - path: "endfieldmodcontroller/sbm/procs.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.procs.spawn_detached"
    description:
      zh: >
          分离方式启动。
          
      en: >
          Spawn detached.
          
---
