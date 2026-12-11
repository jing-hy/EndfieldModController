---
uid: bf6172b9
id: modecontroller.backend.baseline
parent: modecontroller.backend
tags: [baseline, game, restore]
name: {zh: "游戏原版基线", en: "Game Original Baseline"}
description:
  zh: >
      回答三件事：原版长什么样（采集并留一份旧基线）、现在对不对（每次一键启动前只读核对，锚点变了才刷新）、官方怎么说（导入官方清单、逐文件比对，拿不到官方数据就如实报 unknown 绝不判通过）。判“是不是我们铺的 proxy”用内容标记与随包哈希白名单，不用大小猜。
      
  en: >
      Answers three questions: what vanilla looked like (captures it and keeps one previous copy), whether it is right now (a read-only check before every launch, refreshed only when the version anchors move) and what upstream says (imports the official manifest and compares per file, reporting unknown rather than passing when the data is unavailable). 'Is this a proxy we laid down' is decided by content markers and bundled hashes, never by file size.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:40:00Z"
fingerprint: pending
source: []
---
