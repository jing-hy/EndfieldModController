---
uid: 5e8c2b90
id: modecontroller.backend.components.fastnet-adapters
parent: modecontroller.backend.components
tags: [download]
name: {zh: "多线下载器的端口实现：把 ports.py 的每个方法薄转发到 net/*。", en: "Download Port Adapters"}
description:
  zh: >
      把 usecases/net/ports.py 声明的六个端口（Http/Pacing/Transfers/Files/Lines/Environment）薄转发到 net/*，零判断。
      
  en: >
      Thin forwarders for the six download ports to net/*; zero decisions.
      
revision: b732a95e4805b350f868e1b6742c4ce84140917e
updated_at: "2026-12-06T13:49:38.390Z"
fingerprint: 47b031d918cf6b07268cfaafd35e9d4a2e8e251cc09bcc2eeceabc9d94c93335
source:
  - path: "endfieldmodcontroller/adapters/net_ports.py"
    line: 1
    end_line: 221
apis: []
deps:
  - kind: call
    to: modecontroller.backend.components.fastnet-net
    label: {zh: "全部转发到接口层", en: "Forwards into net/*"}
---
