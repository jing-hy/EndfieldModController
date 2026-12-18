---
uid: c7a1d017
id: modecontroller.backend.gameclean.usecases.backups
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "备份清单语义", en: "Backup Listing"}
description:
  zh: >
      目录里的一份备份算哪一类（clean / libs / ngx_conflict）、算不算不完整、按什么顺序给用户看；没有清单或清单读不出来的只要 files 里有东西就必须列出来。
      
  en: >
      Which kind a backup is (clean, libs, ngx_conflict), whether it looks incomplete, and in which order users see them. A backup without a readable manifest is still listed as long as files holds something.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.733Z"
fingerprint: defa6acafe280f61d1ef77b8942b827d0d3d309e5009c9c3e48144a4446a0b09
source:
  - path: "endfieldmodcontroller/usecases/gameclean/backups.py"
    line: 1
    end_line: 92
apis:
  - protocol: rpc
    path: "gameclean.backups.list_backups"
    description:
      zh: >
          列出游戏目录备份（**最近的在最前**），并标出它是哪一类备份。
          
      en: >
          Public entry list_backups of Backup Listing.
          
deps:
  - kind: call
    to: modecontroller.backend.gameclean.usecases.paths
    label: {zh: "备份目录", en: "Backup directory"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.rules
    label: {zh: "kind 与排序", en: "Kind and ordering"}
---
