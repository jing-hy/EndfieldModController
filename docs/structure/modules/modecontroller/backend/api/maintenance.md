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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.687Z"
fingerprint: 9500bdf0499c68af121358d76e49ef723ac567ad339b91a1c8ac287da39b0837
source:
  - path: "endfieldmodcontroller/api/mixins/maintenance.py"
    line: 1
    end_line: 374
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
  - kind: call
    to: modecontroller.backend.selfcheck.integrity
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.launch.dlss5-targets
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.reshade.facade
    label: {zh: "调用其函数", en: "Calls its functions"}
  - kind: call
    to: modecontroller.backend.activation.stage
    label: {zh: "调用其函数", en: "Calls its functions"}
---
