---
uid: c01a0010
id: modecontroller.backend.download.usecases.log
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "用例层日志出口", en: "Use-case Logging"}
description:
  zh: >
      三行转发：调用方给了日志回调就写一行，没给就静默。留在用例层是为了不 import 接口层。
      
  en: >
      Three-line forwarder: writes through the caller's callback when given, silent otherwise. Lives here so use cases need not import the interface layer.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.509Z"
fingerprint: 4357835771760adf386080b4fb56de5cc91d2392ed802819b8ff8cfe85e7f342
source:
  - path: "endfieldmodcontroller/usecases/net/log.py"
    line: 1
    end_line: 14
apis: []
---
