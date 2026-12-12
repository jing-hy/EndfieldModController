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
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.524Z"
fingerprint: 769ce05bed1f244480047a25c0c6115019d4f3e2d864909b94e0e00b39908fa1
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
