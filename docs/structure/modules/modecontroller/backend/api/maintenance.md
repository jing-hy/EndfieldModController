---
uid: b1d0c009
id: modecontroller.backend.api.maintenance
parent: modecontroller.backend.api
tags: [api, repair]
name: {zh: "完整性修复与配置回滚", en: "Integrity Repair & Config Rollback"}
description:
  zh: >
      修复类：完整性检查与修复、整份配置回滚，以及乳摇数据同步状态。2026-11-27 起单个 Mod 的修复/回滚接口已随功能移除。
      
  en: >
      Repairing things: the integrity check / repair pair, the whole-config rollback entry, and the jiggle-physics data sync status. Per-mod fix/rollback was removed on 2026-11-27.
      
revision: 254deb2eeb2758ff03ba62e6dc6c8e5f0a3ec624
updated_at: "2026-11-29T10:29:22.443Z"
fingerprint: 91f8a78c1e6f07ab1c68cce189abccdc6f7ba5a4291766646c832639d327b5eb
source:
  - path: "endfieldmodcontroller/api.py"
    line: 4613
    end_line: 13706
  - path: "endfieldmodcontroller/api.py"
    line: 5425
    end_line: 14830
  - path: "endfieldmodcontroller/api.py"
    line: 10642
    end_line: 18475
apis:
  - protocol: rpc
    path: "check_integrity"
    description:
      zh: >
          跑整条自检链，返回逐项结果。
          
      en: >
          Run the whole self-check chain and return per-item results.
          
  - protocol: rpc
    path: "repair_integrity"
    description:
      zh: >
          修复入口：复用与一键启动**完全相同**的那条链。
          
      en: >
          Repair entry: re-runs the exact same chain as one-click launch.
          
  - protocol: rpc
    path: "rollback"
    description:
      zh: >
          整份配置的回滚入口。
          
      en: >
          Whole-config rollback entry.
          
deps:
  - kind: call
    to: modecontroller.backend.game.file-locks
    label: {zh: "还原失败时查出持锁进程并点名", en: "Names the locking process"}
---
