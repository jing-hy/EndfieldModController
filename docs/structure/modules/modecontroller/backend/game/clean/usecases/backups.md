---
uid: c7a1d017
id: modecontroller.backend.game.clean.usecases.backups
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "备份清单语义", en: "Backup Listing"}
description:
  zh: >
      目录里的一份备份算哪一类（clean / libs / ngx_conflict）、算不算不完整、按什么顺序给用户看；没有清单或清单读不出来的只要 files 里有东西就必须列出来。
      
  en: >
      Which kind a backup is (clean, libs, ngx_conflict), whether it looks incomplete, and in which order users see them. A backup without a readable manifest is still listed as long as files holds something.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:40:02.367Z"
fingerprint: 631b915c85f0b18c9e8ba4e68ab9449ea312efd52256e5de0cc2d7760e23c5ab
source:
  - path: "endfieldmodcontroller/usecases/gameclean/backups.py"
    line: 1
    end_line: 92
apis: []
deps:
  - kind: call
    to: modecontroller.backend.game.clean.usecases.paths
    label: {zh: "备份目录", en: "Backup directory"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.rules
    label: {zh: "kind 与排序", en: "Kind and ordering"}
---
