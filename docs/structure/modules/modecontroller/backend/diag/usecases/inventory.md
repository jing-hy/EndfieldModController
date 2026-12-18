---
uid: e28e0f33
id: modecontroller.backend.diag.usecases.inventory
parent: modecontroller.backend.diag.usecases
tags: [diagnostics]
name: {zh: "游戏目录清单", en: "Game Inventory"}
description:
  zh: >
      proxy 归属/原版备份/plugin/本次写过没有。
      
  en: >
      proxy 归属/原版备份/plugin/本次写过没有。
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.695Z"
fingerprint: 4ca40e1d60b076f79685b2c037bec018f88d069628085668a898f2123b7a06a0
source:
  - path: "endfieldmodcontroller/usecases/diag/inventory.py"
    line: 1
    end_line: 195
apis:
  - protocol: rpc
    path: "game_dir_inventory_text"
    description:
      zh: >
          对外接口 game_dir_inventory_text
          
      en: >
          Public entry game_dir_inventory_text
          
deps:
  - kind: call
    to: modecontroller.backend.diag.usecases.collect
    label: {zh: "同层用例", en: "sibling use case"}
  - kind: call
    to: modecontroller.backend.diag.usecases.ports
    label: {zh: "同层用例", en: "sibling use case"}
---
