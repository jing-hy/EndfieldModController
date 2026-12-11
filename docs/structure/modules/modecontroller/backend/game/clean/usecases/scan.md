---
uid: c7a1d015
id: modecontroller.backend.game.clean.usecases.scan
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "审计扫描", en: "Audit Scan"}
description:
  zh: >
      读游戏目录、按固定顺序扫十类位置、逐条套判据、去重后给出清单与计数；另给一个不算哈希的轻量快照（净化后铺回了哪些靠它做差集）。只读，不动文件。
      
  en: >
      Walks the game folder in a fixed order across ten kinds of positions, applies the judgement to each, de-duplicates and reports. Also a hash-free snapshot used to diff what was re-deployed after a purge. Read-only.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.348Z"
fingerprint: ec7819c5da67dd5379ab854f2d3c1b3ef401ad3ced24dcd63b245f0dddcadf7e
source:
  - path: "endfieldmodcontroller/usecases/gameclean/scan.py"
    line: 1
    end_line: 512
apis:
  - protocol: rpc
    path: "game_clean.audit"
    description:
      zh: >
          读游戏目录，列清哪些东西不属于它（已分类、已算哈希）—— 只读的那一半。
          
      en: >
          Read the game folder and list what does not belong there, classified and hashed — the read-only half.
          
deps:
  - kind: call
    to: modecontroller.backend.game.clean.usecases.models
    label: {zh: "产出发现", en: "Produces findings"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.paths
    label: {zh: "相对路径", en: "Relative paths"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.rules
    label: {zh: "套判据", en: "Applies the rules"}
---
