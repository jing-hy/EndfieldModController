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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 051902e3245ab9a75505a9a79bd9fbf7ae4fdde54eb5a1b85593284cd1e171e2
source:
  - path: "endfieldmodcontroller/sbm/layout.py"
    line: 1
    end_line: 93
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
