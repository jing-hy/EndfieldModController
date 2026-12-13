---
uid: b1d1400a
id: modecontroller.scripts.push
parent: modecontroller.scripts
tags: [git]
name: {zh: "快照与推送", en: "Snapshot & Push"}
description:
  zh: >
      推送 main 的唯一出口：先做状态快照（失败就不推）→ 同步并单独提交 docs/structure → 带 GH_TOKEN 推 main（token 在输出里打码）→ 打印推送前后 hash 核对。2026-12-05 起不再刷新记忆日志（AI 记忆日志机制已停用）。
      
  en: >
      The only push path: snapshot first (abort if it fails), sync and commit docs/structure, push main with GH_TOKEN (masked), and print before/after hashes. Since 2026-12-05 it no longer refreshes a memory log (that mechanism was retired).
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.987Z"
fingerprint: 7eaf5c9cb837b72cb8f9298ec774d2c628852f7ed6ff9acb430db2c813099d8f
source:
  - path: "scripts/push.py"
    line: 1
    end_line: 219
apis:
  - protocol: rpc
    path: "scripts.push"
    description:
      zh: >
          先快照环境，再推 main —— **快照失败就不推**。
          
      en: >
          Snapshot the environment first, then push main — and refuse to push at all if the snapshot failed.
          
---
