---
uid: c7a1d003
id: modecontroller.backend.game.clean.interface.constants
parent: modecontroller.backend.game.clean.interface
tags: [clean]
name: {zh: "净化名单与分类标签", en: "Purge Lists & Labels"}
description:
  zh: >
      原版不会有那些名字（loader proxy / 插件数据 / ReShade 痕迹 / DLSS5 运行库 / 遗留备份）、分类的中文标签、备份目录名，以及「游戏原版自带」的位置名单。纯数据，不含判据。
      
  en: >
      The names vanilla never has (loader proxies, plugin data, ReShade traces, DLSS5 runtime, leftover backups), the category labels, backup directory names, and the positions the game itself ships. Pure data, no judgement.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.510Z"
fingerprint: 7f3dc1a82e397763e864c28eb0cfc6984cf24df7b36e1332d67b2d49ffed92c6
source:
  - path: "endfieldmodcontroller/gameclean/constants.py"
    line: 1
    end_line: 93
apis:
  - protocol: rpc
    path: "game.constants.BACKUP_DIR_NAME"
    description:
      zh: >
          BACKUP_DIR_NAME
          
      en: >
          BACKUP_DIR_NAME
          
---
