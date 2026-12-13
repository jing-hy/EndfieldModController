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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.943Z"
fingerprint: 57fbd7574e53b58b767cbd2cedc169fa11a65f5db2843dd3abd1d8f12d0b78c0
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
