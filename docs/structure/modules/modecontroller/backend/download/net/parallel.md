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
      
revision: bcde8d899b27721bc212fd0cd9cdfa96d9c8b586
updated_at: "2026-12-12T12:57:25.869Z"
fingerprint: 913d53929d59a0c200c99fa366ffc4d9f9f8f4af7ceeb417ece9c7392c15fd3a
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
