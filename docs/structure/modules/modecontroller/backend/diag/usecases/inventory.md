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
      
revision: a5f2d0586bacc080ee0a94133671c18e38eb57c1
updated_at: "2026-12-11T17:07:03.996Z"
fingerprint: a502e06fa1b8f514f8005d90b1898752a7b46cc45b0cbbc257179af3e341586c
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
