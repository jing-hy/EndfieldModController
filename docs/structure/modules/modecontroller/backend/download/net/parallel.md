---
uid: c02a0007
id: modecontroller.backend.download.net.parallel
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "并发抢块", en: "Parallel Chunking"}
description:
  zh: >
      共享块队列谁空谁领：长块优先、块级断点续传、多线路抢块与连挂淘汰、进度只增不减的高水位，每次重试换一条线路。
      
  en: >
      A shared chunk queue: longest-first, block-level resume, multi-line grabbing with eviction, a monotonic progress high-water mark, and line switching per retry.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.715Z"
fingerprint: e69922952de20177656ccac25de7247863c7efd1d5f30fbb41d9b4ada188a3fa
source:
  - path: "endfieldmodcontroller/net/parallel.py"
    line: 1
    end_line: 291
apis:
  - protocol: file
    path: "parallel"
    description:
      zh: >
          纯数据/配置：并发抢块；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Parallel Chunking); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.http
    label: {zh: "读连接", en: "Reads via HTTP"}
  - kind: call
    to: modecontroller.backend.download.net.pacing
    label: {zh: "窗口与速度", en: "Window and speed"}
  - kind: call
    to: modecontroller.backend.download.net.parts
    label: {zh: "块记录", en: "Chunk records"}
---
