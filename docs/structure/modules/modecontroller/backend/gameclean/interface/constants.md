---
uid: c7a1d003
id: modecontroller.backend.gameclean.interface.constants
parent: modecontroller.backend.gameclean.interface
tags: [clean]
name: {zh: "净化名单与分类标签", en: "Purge Lists & Labels"}
description:
  zh: >
      原版不会有那些名字（loader proxy / 插件数据 / ReShade 痕迹 / DLSS5 运行库 / 遗留备份）、分类的中文标签、备份目录名，以及「游戏原版自带」的位置名单。纯数据，不含判据。
      
  en: >
      The names vanilla never has (loader proxies, plugin data, ReShade traces, DLSS5 runtime, leftover backups), the category labels, backup directory names, and the positions the game itself ships. Pure data, no judgement.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T16:02:51.753Z"
fingerprint: c316b632929524e3a33103b6576be1fc652b0d0ed1278da3019b7f449d0fccff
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
