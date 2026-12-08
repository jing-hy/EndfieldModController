---
uid: b1d10001
id: modecontroller.backend.game.clean-audit
parent: modecontroller.backend.game
state: deprecated
replacement: modecontroller.backend.game.clean.usecases.scan
tags: [audit, deprecated]
name: {zh: "游戏目录审计（已拆分）", en: "Game Folder Audit (split)"}
description:
  zh: >
      拆包前按行号切出来的审计节点（game_clean.py 235-538）。2026-12-08 卡 #33 已按职责拆成「游戏目录审计与还原」子树，审计规则与扫描分别是 usecases.rules / usecases.scan；本节点只作为历史 id 与旧变更记录的锚点保留。
  en: >
      The pre-split audit node (line ranges of game_clean.py). Card #33 split it into the Audit/Clean/Restore sub-tree on 2026-12-08; the rules and the scan now live in usecases.rules / usecases.scan. This node stays only as an anchor for historical ids and change records.
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-09T00:40:00Z"
fingerprint: pending
source: []
apis: []
---
