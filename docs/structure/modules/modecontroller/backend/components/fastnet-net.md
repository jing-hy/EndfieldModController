---
uid: 7a1f3c02
id: modecontroller.backend.components.fastnet-net
parent: modecontroller.backend.components
tags: [download]
name: {zh: "多线下载器接口层（net/）", en: "Multi-Line Downloader Interface (net/)"}
description:
  zh: >
      只负责「怎么动手」：打开连接与探测、分片读写、续传 sidecar、线路成绩缓存、磁盘与锁原语。判断一律不下放 —— 顺序在 usecases/net/。
      
  en: >
      The how-to layer: opening/probing connections, chunked transfers, resume sidecars, line cache and disk/lock primitives. No decisions.
      
revision: b732a95e4805b350f868e1b6742c4ce84140917e
updated_at: "2026-12-06T13:49:37.960Z"
fingerprint: 65ff3f0322735e70411f90db9f67dc619e581c81dc10094715a26f58f429aa37
source:
  - path: "endfieldmodcontroller/net/__init__.py"
    line: 1
    end_line: 6
  - path: "endfieldmodcontroller/net/constants.py"
    line: 1
    end_line: 295
  - path: "endfieldmodcontroller/net/env.py"
    line: 1
    end_line: 65
  - path: "endfieldmodcontroller/net/files.py"
    line: 1
    end_line: 82
  - path: "endfieldmodcontroller/net/http.py"
    line: 1
    end_line: 216
  - path: "endfieldmodcontroller/net/lines_cache.py"
    line: 1
    end_line: 92
  - path: "endfieldmodcontroller/net/locks.py"
    line: 1
    end_line: 25
  - path: "endfieldmodcontroller/net/log.py"
    line: 1
    end_line: 12
  - path: "endfieldmodcontroller/net/pacing.py"
    line: 1
    end_line: 89
  - path: "endfieldmodcontroller/net/parallel.py"
    line: 1
    end_line: 291
  - path: "endfieldmodcontroller/net/parts.py"
    line: 1
    end_line: 84
  - path: "endfieldmodcontroller/net/sequential.py"
    line: 1
    end_line: 135
  - path: "endfieldmodcontroller/net/urls.py"
    line: 1
    end_line: 24
apis: []
---
