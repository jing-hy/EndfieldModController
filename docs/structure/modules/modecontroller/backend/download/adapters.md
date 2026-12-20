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
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: 5ce925f257b2fa91131267c4723bcd70224b077153ea885db9939f580987ce9a
source:
  - path: "endfieldmodcontroller/adapters/net_ports.py"
    line: 1
    end_line: 237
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
