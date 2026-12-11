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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.326Z"
fingerprint: 0e2d8c1b56cdc072ef6ba904e55378635eeb9dc8b52542e2fa91642763c6be44
source:
  - path: "endfieldmodcontroller/net/parallel.py"
    line: 1
    end_line: 291
apis: []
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
