---
uid: 8f44efc1
id: modecontroller.backend.diag.usecases.collect
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "采集留痕", en: "Capture Manifest"}
description:
  zh: >
      采集清单条目与本次运行写过没有。
      
  en: >
      采集清单条目与本次运行写过没有。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.638Z"
fingerprint: aa742a9fb27a8b6599730af9f6ba64ab1be2defba425c7dbdd2dd7acf1dd73f8
source:
  - path: "endfieldmodcontroller/usecases/diag/collect.py"
    line: 1
    end_line: 129
apis:
  - protocol: rpc
    path: "new_manifest"
    description:
      zh: >
          对外接口 new_manifest
          
      en: >
          Public entry new_manifest
          
  - protocol: rpc
    path: "manifest_add"
    description:
      zh: >
          对外接口 manifest_add
          
      en: >
          Public entry manifest_add
          
  - protocol: rpc
    path: "is_fresh"
    description:
      zh: >
          对外接口 is_fresh
          
      en: >
          Public entry is_fresh
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
