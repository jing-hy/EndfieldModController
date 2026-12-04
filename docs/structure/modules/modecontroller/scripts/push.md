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
      
revision: d7a2fdc968393f67e34409fb13eee54b1bda3cdc
updated_at: "2026-12-04T17:08:26.763Z"
fingerprint: 59d73eddd0861cf19bb8a493ff41d660c4bf5a379c67d23e4405bd20d259d4b6
source:
  - path: "scripts/push.py"
    line: 1
    end_line: 217
apis:
  - protocol: rpc
    path: "scripts.push"
    description:
      zh: >
          先快照环境，再推 main —— **快照失败就不推**。
          
      en: >
          Snapshot the environment first, then push main — and refuse to push at all if the snapshot failed.
          
---
