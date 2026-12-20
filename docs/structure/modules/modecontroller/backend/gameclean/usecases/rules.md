---
uid: c7a1d014
id: modecontroller.backend.gameclean.usecases.rules
parent: modecontroller.backend.gameclean.usecases
tags: [clean]
name: {zh: "判据（纯判定）", en: "Judgement Rules"}
description:
  zh: >
      什么算第三方、什么必须原地留着：三级判据（官方快照 → 可信本地基线 → 内容标记）、用户配置豁免、plugin 项分类、ReShade 内容级判定、备份变体名、备份 kind 与排序。全是纯函数，可单测。
      
  en: >
      What counts as third-party and what must stay: the three-level judgement (official snapshot, trusted local baseline, content markers), user-config exemption, plugin item classification, ReShade content check, backup variant names, backup kind and ordering. All pure functions.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: ce3e56779b4907fe150665bbb1015de5764a6ac33337fd75f616fd17a8f10376
source:
  - path: "endfieldmodcontroller/usecases/gameclean/rules.py"
    line: 1
    end_line: 242
apis:
  - protocol: rpc
    path: "game.rules.KEEP"
    description:
      zh: >
          KEEP
          
      en: >
          KEEP
          
deps:
  - kind: reference
    to: modecontroller.backend.gameclean.interface.constants
    label: {zh: "导入并使用", en: "Imports and uses"}
---
