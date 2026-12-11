---
uid: c7a1d014
id: modecontroller.backend.game.clean.usecases.rules
parent: modecontroller.backend.game.clean.usecases
tags: [clean]
name: {zh: "判据（纯判定）", en: "Judgement Rules"}
description:
  zh: >
      什么算第三方、什么必须原地留着：三级判据（官方快照 → 可信本地基线 → 内容标记）、用户配置豁免、plugin 项分类、ReShade 内容级判定、备份变体名、备份 kind 与排序。全是纯函数，可单测。
      
  en: >
      What counts as third-party and what must stay: the three-level judgement (official snapshot, trusted local baseline, content markers), user-config exemption, plugin item classification, ReShade content check, backup variant names, backup kind and ordering. All pure functions.
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.347Z"
fingerprint: d7a40ca6747371eb7d9ec9bbc6936e0985307e86d34f2a245f792fccc9f00a42
source:
  - path: "endfieldmodcontroller/usecases/gameclean/rules.py"
    line: 1
    end_line: 214
apis: []
deps:
  - kind: reference
    to: modecontroller.backend.game.clean.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
