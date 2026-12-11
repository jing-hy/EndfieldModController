---
uid: 6f7d3406
id: modecontroller.backend.diag.usecases.snapshot
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "运行时快照", en: "Runtime Snapshot"}
description:
  zh: >
      决定注入成不成立的那批文件与进程各记一行。
      
  en: >
      决定注入成不成立的那批文件与进程各记一行。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.335Z"
fingerprint: 7b3203f152b44b6edff910bb934ef86cd11dfad166cb0d6954819c49c3c5b4e5
source:
  - path: "endfieldmodcontroller/usecases/diag/snapshot.py"
    line: 1
    end_line: 151
apis:
  - protocol: rpc
    path: "is_reshade_artifact"
    description:
      zh: >
          对外接口 is_reshade_artifact
          
      en: >
          Public entry is_reshade_artifact
          
  - protocol: rpc
    path: "log_runtime_snapshot"
    description:
      zh: >
          对外接口 log_runtime_snapshot
          
      en: >
          Public entry log_runtime_snapshot
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.events
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
