---
uid: 30e93a73
id: modecontroller.backend.sbm.usecases.remove
parent: modecontroller.backend.sbm.usecases
tags: [refactor-v2]
name: {zh: "卸下与护栏", en: "Uninstall and Guards"}
description:
  zh: >
      移除 plugin 下的插件副本；历史 loader 只在没有别的插件时还原，缺原版取不回**保留注入不动**。
      
  en: >
      Remove plugin copies; restore a legacy loader only when no other plugin exists, and keep the injection untouched when the original cannot be fetched.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.687Z"
fingerprint: 59753f252503722f7b1c5bd9154537c005acb360ddf67f395f9b0f7c52522865
source:
  - path: "endfieldmodcontroller/usecases/sbm/remove.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.remove.remove"
    description:
      zh: >
          卸下乳摇注入。
          
      en: >
          Remove the injection.
          
---
