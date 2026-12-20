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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: fcf89aa8d8530b72de47fe7e7b7edf590dd5e58ddc2d687607e04752b4c747d7
source:
  - path: "endfieldmodcontroller/usecases/sbm/remove.py"
    line: 1
    end_line: 103
apis:
  - protocol: rpc
    path: "sbm.remove.remove"
    description:
      zh: >
          卸下乳摇注入。
          
      en: >
          Remove the injection.
          
---
