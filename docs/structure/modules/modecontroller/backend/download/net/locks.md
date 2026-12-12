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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.729Z"
fingerprint: 18fba135d63f2aec3b5568ff8cc99f05e29036035b6f277b1f3e073c21168a47
source:
  - path: "endfieldmodcontroller/net/locks.py"
    line: 1
    end_line: 25
apis:
  - protocol: file
    path: "locks"
    description:
      zh: >
          纯数据/配置：目标锁；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Target Locks); nothing callable, values are read directly.
          
---
