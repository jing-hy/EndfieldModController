---
uid: "47535016"
id: modecontroller.backend.sbm.interface.originals
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "原版取回", en: "Original Module Retrieval"}
description:
  zh: >
      按官方 CDN 取回被顶替的系统模块（本地不再留官方副本）。
      
  en: >
      Fetch an overwritten system module back from the official CDN; no local official copy is kept.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.555Z"
fingerprint: 3f6df3d1d179d21c635b26bd64b5258f7857e33cd0b7a6a9920a780db81e5888
source:
  - path: "endfieldmodcontroller/sbm/originals.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.originals.download_official"
    description:
      zh: >
          从官方 CDN 取回原版文件。
          
      en: >
          Fetch the original file from the official CDN.
          
---
