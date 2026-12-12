---
uid: 36b056ac
id: modecontroller.backend.sbm.interface.layout
parent: modecontroller.backend.sbm.interface
tags: [refactor-v2]
name: {zh: "布局与数据根", en: "Layout and Data Root"}
description:
  zh: >
      游戏目录、工具目录、注入落点、插件数据根（= 注入 DLL 的上一层）、管理器 settings。
      
  en: >
      Game folder, tool folder, injection target, plugin data root (the folder above the injected DLL) and manager settings.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.555Z"
fingerprint: d7664e2278b736ff4ec723447653e19679c9817c636dc2bd0a874f7e72935298
source:
  - path: "endfieldmodcontroller/sbm/layout.py"
    line: 1
apis:
  - protocol: rpc
    path: "sbm.layout.game_dir"
    description:
      zh: >
          游戏目录。
          
      en: >
          Game folder.
          
  - protocol: rpc
    path: "sbm.layout.plugin_target"
    description:
      zh: >
          注入落点 plugin/sbm.dll。
          
      en: >
          Injection target plugin/sbm.dll.
          
  - protocol: rpc
    path: "sbm.layout.data_dir"
    description:
      zh: >
          插件数据目录 SecondaryMotion。
          
      en: >
          Plugin data folder SecondaryMotion.
          
---
