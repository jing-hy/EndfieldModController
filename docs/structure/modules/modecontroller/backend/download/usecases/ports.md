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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 27850fe2d1914fc6e4a7128d138a55da59f52cba311e29a9dd9264ae3b1754e6
source:
  - path: "endfieldmodcontroller/usecases/net/ports.py"
    line: 1
    end_line: 164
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
