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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.735Z"
fingerprint: b31eb63f9f1acedb7646e3b5663b1b033364b06131351bb4572b9241f4634a42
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
