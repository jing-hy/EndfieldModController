---
uid: c7a1d016
id: modecontroller.backend.game.clean.usecases.clean
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "净化编排", en: "Purge Orchestration"}
description:
  zh: >
      先审计、再写 in_progress 清单、逐条「先备份后移走」、按可信基线补回原版、最后才搬遗留 .bak、写 complete 清单；另有隔离 NGX 注入器（OptiScaler）。顺序与失败怎么算都写在这里。
      
  en: >
      Audit first, write the in_progress manifest, move each finding only after its backup exists, put official modules back from a trusted baseline, move leftover .bak files last, then write the complete manifest. Also quarantines NGX injectors (OptiScaler).
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.346Z"
fingerprint: baae621f373507d4957b16b0bc27bd5e784ca58afdd7c2242ef50fafe4999cbc
source:
  - path: "endfieldmodcontroller/usecases/gameclean/clean.py"
    line: 1
    end_line: 405
apis:
  - protocol: rpc
    path: "game_clean.backup_and_clean"
    description:
      zh: >
          把第三方文件移进带时间戳的备份（**从不删除**），并把真正的系统模块补回去。
          
      en: >
          Move third-party files into a timestamped backup (never delete) and put the real system modules back.
          
  - protocol: rpc
    path: "game_clean.quarantine_injector"
    description:
      zh: >
          把抢了 DLSS5 hook 的第三方 NGX 注入器（如 OptiScaler）**备份后移走** —— 可还原。
          
      en: >
          Quarantine a third-party NGX injector (e.g. OptiScaler) that is stealing DLSS5's hook — backed up and reversible.
          
deps:
  - kind: call
    to: modecontroller.backend.game.clean.usecases.scan
    label: {zh: "先审计", en: "Audits first"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.models
    label: {zh: "按发现搬移", en: "Moves per finding"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.paths
    label: {zh: "备份落点", en: "Backup locations"}
  - kind: call
    to: modecontroller.backend.game.clean.usecases.rules
    label: {zh: "补回判据", en: "Restore judgement"}
---
