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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.534Z"
fingerprint: c0d18ddd83b58184d9003b279034abeb88f8152fe98e2cf9e65ddfa6e021817b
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
