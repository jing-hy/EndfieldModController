---
uid: c7a1c001
id: modecontroller.backend.game.clean
parent: modecontroller.backend.game
tags: [clean]
name: {zh: "游戏目录审计与还原", en: "Game Folder Audit, Clean & Restore"}
description:
  zh: >
      把游戏目录恢复成「原版状态」的完整链路：审计（哪些东西不属于它）、净化（先备份、再移走、按可信基线补回原版）、还原（按清单原样搬回）。一个文件一个节点：门面只转发与注入端口，用例层决定该动不动与按什么顺序，接口层只负责动手。
      
  en: >
      The whole chain that brings the game folder back to vanilla: audit what does not belong, purge it by backing up first then moving it aside (and putting the official module back from a trusted baseline), and restore it from a manifest. One file per node: the facade forwards and injects ports, the use-case layer decides, the interface layer acts.
      
revision: de29b0d247ea505bdfd2941186b02136b763491b
updated_at: "2026-12-08T16:40:02.364Z"
fingerprint: pending
source: []
---
