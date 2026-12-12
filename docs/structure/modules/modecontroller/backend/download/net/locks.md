---
uid: c02a0011
id: modecontroller.backend.download.net.locks
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "目标锁", en: "Target Locks"}
description:
  zh: >
      同一个目标文件（大小写与相对路径不同也算）只允许一个任务在写，撞车就明确拒绝而不是共写临时文件。
      
  en: >
      One writer per target file (case and relative paths normalised); a collision is refused instead of sharing a temp file.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.646Z"
fingerprint: 18fba135d63f2aec3b5568ff8cc99f05e29036035b6f277b1f3e073c21168a47
source:
  - path: "endfieldmodcontroller/net/locks.py"
    line: 1
    end_line: 25
apis: []
---
