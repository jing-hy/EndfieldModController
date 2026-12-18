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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.712Z"
fingerprint: dea9f2d991abdbfbbcd070f1f8f87b5e61398e91abab158d622da28eca1a967e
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
