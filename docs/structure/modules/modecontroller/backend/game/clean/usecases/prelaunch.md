---
uid: c7a1d019
id: modecontroller.backend.game.clean.usecases.prelaunch
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "启动前净化", en: "Pre-Launch Purge"}
description:
  zh: >
      一键启动前该不该净化：总闸（含 Lite）开着就强制、设置关掉就跳过、游戏在跑就跳过，其余交给净化编排。顺序必须是「先净化 → 后补齐」。
      
  en: >
      Whether to purge before a launch: forced when the master switch (including Lite) is on, skipped when the setting is off or the game is running; otherwise the purge orchestration does the work. The order must be purge first, re-deploy after.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.347Z"
fingerprint: 2601232183e9cf5967eb01a3c3f2a6832769ae832b5b7bb83e69e9e9e97a45fa
source:
  - path: "endfieldmodcontroller/usecases/gameclean/prelaunch.py"
    line: 1
    end_line: 54
apis: []
deps:
  - kind: call
    to: modecontroller.backend.game.clean.usecases.clean
    label: {zh: "执行净化", en: "Runs the purge"}
---
