---
uid: c7a1d019
id: modecontroller.backend.gameclean.usecases.prelaunch
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "启动前净化", en: "Pre-Launch Purge"}
description:
  zh: >
      一键启动前该不该净化：总闸（含 Lite）开着就强制、设置关掉就跳过、游戏在跑就跳过，其余交给净化编排。顺序必须是「先净化 → 后补齐」。
      
  en: >
      Whether to purge before a launch: forced when the master switch (including Lite) is on, skipped when the setting is off or the game is running; otherwise the purge orchestration does the work. The order must be purge first, re-deploy after.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:36:57.409Z"
fingerprint: f78a671c50ee432d35893c0ed5a1d8d6f178f885c05ad9c42cab631012413332
source:
  - path: "endfieldmodcontroller/usecases/gameclean/prelaunch.py"
    line: 1
    end_line: 54
apis:
  - protocol: rpc
    path: "gameclean.prelaunch.auto_clean_before_launch"
    description:
      zh: >
          一键启动前的自动净化（设置页开关 `clear_game_injections_on_launch`，**默认开**）。
          
      en: >
          Public entry auto_clean_before_launch of Pre-Launch Purge.
          
deps:
  - kind: call
    to: modecontroller.backend.gameclean.usecases.clean
    label: {zh: "执行净化", en: "Runs the purge"}
---
