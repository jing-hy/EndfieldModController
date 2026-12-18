---
uid: c7a1d015
id: modecontroller.backend.gameclean.usecases.scan
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "审计扫描", en: "Audit Scan"}
description:
  zh: >
      读游戏目录、按固定顺序扫十类位置、逐条套判据、去重后给出清单与计数；另给一个不算哈希的轻量快照（净化后铺回了哪些靠它做差集）。只读，不动文件。
      
  en: >
      Walks the game folder in a fixed order across ten kinds of positions, applies the judgement to each, de-duplicates and reports. Also a hash-free snapshot used to diff what was re-deployed after a purge. Read-only.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:36:57.409Z"
fingerprint: ef3c8d12c5ad50daf0bd6a7d74ea1f9cd38b7db15562e3a6899d9612fea7d5dd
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
    to: modecontroller.backend.gameclean.usecases.models
    label: {zh: "产出发现", en: "Produces findings"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.paths
    label: {zh: "相对路径", en: "Relative paths"}
  - kind: call
    to: modecontroller.backend.gameclean.usecases.rules
    label: {zh: "套判据", en: "Applies the rules"}
---
