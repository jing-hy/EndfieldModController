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
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T15:32:28.944Z"
fingerprint: b536ba3a7a672b74715fa654225fa7f78cc98611481f419f310b830a4391e23b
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
