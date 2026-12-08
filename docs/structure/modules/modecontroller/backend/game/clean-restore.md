---
uid: b1d10002
id: modecontroller.backend.game.clean-restore
parent: modecontroller.backend.game
state: deprecated
replacement: modecontroller.backend.game.clean.facade
tags: [clean, deprecated]
name: {zh: "备份净化与还原（已拆分）", en: "Backup, Clean & Restore (split)"}
description:
  zh: >
      拆包前按行号切出来的净化/还原节点（game_clean.py 607-1297）。2026-12-08 卡 #33 已拆成「游戏目录审计与还原」子树：净化编排在 usecases.clean、备份清单在 usecases.backups、还原在 usecases.restore，公开入口仍由门面统一给；本节点只作为历史 id 与旧变更记录的锚点保留。
  en: >
      The pre-split clean/restore node (line ranges of game_clean.py). Card #33 split it into the Audit/Clean/Restore sub-tree on 2026-12-08: purge orchestration in usecases.clean, backup semantics in usecases.backups, restore in usecases.restore, with the facade still owning every public entry. This node stays only as an anchor.
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-09T00:40:00Z"
fingerprint: pending
source: []
apis: []
---
