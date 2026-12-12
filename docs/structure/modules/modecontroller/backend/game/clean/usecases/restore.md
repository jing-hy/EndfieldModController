---
uid: c7a1d018
id: modecontroller.backend.game.clean.usecases.restore
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "还原与通用备份", en: "Restore & Generic Backup"}
description:
  zh: >
      按清单把游戏目录放回净化前（只从 clean / libs 里挑、确认能还原才删系统模块、目标必须落在游戏目录内）；以及「只备份不替换」的通用入口（运行库替换前的原版）。
      
  en: >
      Put the game folder back from a manifest (only clean / libs sources, delete a system module only when its proxy is restorable, targets must stay inside the game folder), plus the backup-only entry used before replacing runtime libraries.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.513Z"
fingerprint: 1896d08cda099e3a69fd30031b5176314307172c21d3604e8e8c86e0757d139d
source:
  - path: "endfieldmodcontroller/usecases/gameclean/restore.py"
    line: 1
    end_line: 236
apis:
  - protocol: rpc
    path: "game_clean.restore"
    description:
      zh: >
          按清单还原备份，逐文件进行，并做路径越界校验。
          
      en: >
          Restore a backup by its manifest, one file at a time, with path-escape checks.
          
deps:
  - kind: call
    to: modecontroller.backend.game.clean.usecases.backups
    label: {zh: "挑还原源", en: "Picks the source backup"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.paths
    label: {zh: "清单与落点", en: "Manifest and targets"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.rules
    label: {zh: "越界校验", en: "Path-escape checks"}
---
