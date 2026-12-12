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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.557Z"
fingerprint: 5be1bfa0473c5900e8777586ce4596c7a187e2e60327610f4cad85669ae07f36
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
