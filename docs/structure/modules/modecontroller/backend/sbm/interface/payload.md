---
uid: b7c7418a
id: modecontroller.backend.sbm.interface.payload
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "载荷源", en: "Payload Sources"}
description:
  zh: >
      随包 assets 优先、乳摇工具目录其次；逐文件挑第一个存在的；内容比对避免无谓覆盖。
      
  en: >
      Bundled assets first, the tool folder second; pick the first existing file per item; compare content to avoid needless overwrites.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.686Z"
fingerprint: 6c81725e43127ac4d00b79c95ee3f76762ddc6e71ac24704c064738d862baf64
source:
  - path: "endfieldmodcontroller/sbm/payload.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.payload.candidates"
    description:
      zh: >
          候选载荷源（按优先级）。
          
      en: >
          Candidate payload roots in priority order.
          
  - protocol: rpc
    path: "sbm.payload.pick_first"
    description:
      zh: >
          挑第一个存在的文件。
          
      en: >
          Pick the first existing file.
          
---
