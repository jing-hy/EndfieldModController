---
uid: 424af2f3
id: modecontroller.backend.appupdate.usecases.choose
parent: modecontroller.backend.appupdate.usecases
tags: [refactor-v2]
name: {zh: "载荷挑选", en: "Payload Selection"}
description:
  zh: >
      先按版本形态过滤，再主程序优先，再比版本。
      
  en: >
      Filter by edition, prefer the main name, then compare versions.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.489Z"
fingerprint: 530246294177e2a2252cd2e920e51c94b068dd95b4ed6991485829dee18ba09c
source:
  - path: "endfieldmodcontroller/usecases/appupdate/choose.py"
    line: 1
apis:
  - protocol: rpc
    path: "appupdate.choose.pick_asset"
    description:
      zh: >
          从 release 里挑本版载荷。
          
      en: >
          Pick this edition's payload.
          
---
