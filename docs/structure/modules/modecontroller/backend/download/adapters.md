---
uid: c03a0001
id: modecontroller.backend.download.adapters
parent: modecontroller.backend.download
tags: [download]
name: {zh: "端口实现", en: "Port Adapters"}
description:
  zh: >
      把六个端口（网络、节奏、分片传输、磁盘、线路成绩、本机环境）逐个薄转发到接口层，零判断、零异常翻译。
      
  en: >
      Thin forwarders from the six ports to the interface layer; no decisions, no exception translation.
      
revision: e90e871531387b04bed4d70e2b525f5df827819a
updated_at: "2026-12-15T15:32:28.943Z"
fingerprint: 75f78b2327b275b93d32ef5f2057826f80dcf4bd08ea022d9e71852c56b1491f
source:
  - path: "endfieldmodcontroller/adapters/net_ports.py"
    line: 1
    end_line: 221
apis:
  - protocol: rpc
    path: "download.adapters.NetPorts"
    description:
      zh: >
          NetPorts
          
      en: >
          NetPorts
          
deps:
  - kind: call
    to: modecontroller.backend.download.net
    label: {zh: "转发到接口层", en: "Forwards to net"}
  - kind: call
    to: modecontroller.backend.download.usecases.ports
    label: {zh: "实现其声明", en: "Implements the ports"}
---
