---
uid: c7a1d018
id: modecontroller.backend.gameclean.usecases.restore
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "还原与通用备份", en: "Restore & Generic Backup"}
description:
  zh: >
      按清单把游戏目录放回净化前（只从 clean / libs 里挑、确认能还原才删系统模块、目标必须落在游戏目录内）；以及「只备份不替换」的通用入口（运行库替换前的原版）。
      
  en: >
      Put the game folder back from a manifest (only clean / libs sources, delete a system module only when its proxy is restorable, targets must stay inside the game folder), plus the backup-only entry used before replacing runtime libraries.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 363ca01899eaf5d8595c752b93e93d881b01fbf48701f3e14feb56fdd733620d
source:
  - path: "endfieldmodcontroller/usecases/gameclean/restore.py"
    line: 1
    end_line: 247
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
    to: modecontroller.backend.gameclean.usecases.backups
    label: {zh: "挑还原源", en: "Picks the source backup"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.paths
    label: {zh: "清单与落点", en: "Manifest and targets"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.rules
    label: {zh: "越界校验", en: "Path-escape checks"}
---
