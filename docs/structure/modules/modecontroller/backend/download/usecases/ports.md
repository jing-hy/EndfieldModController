---
uid: c01a0001
id: modecontroller.backend.download.usecases.ports
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "端口声明", en: "Port Declarations"}
description:
  zh: >
      下载要外部提供哪六种能力：网络、节奏、分片传输、磁盘、线路成绩、本机环境。只写形状，不写实现。
      
  en: >
      Declares the six capabilities the downloader needs from outside: network, pacing, transfers, disk, line scores and host environment.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.941Z"
fingerprint: 041c27a9a8313a24abd1686126328235b5a43c0faa3fa44cb13a5bd857a65533
source:
  - path: "endfieldmodcontroller/usecases/net/ports.py"
    line: 1
    end_line: 152
apis:
  - protocol: rpc
    path: "download.ports.Http"
    description:
      zh: >
          Http
          
      en: >
          Http
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "纯数据依赖", en: "Pure data"}
---
