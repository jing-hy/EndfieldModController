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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.719Z"
fingerprint: 7e8551d060305821bc0de22d51a2c8376ebdae53e90e5ec3149b5c10084c68bb
source:
  - path: "endfieldmodcontroller/usecases/net/log.py"
    line: 1
    end_line: 14
apis:
  - protocol: rpc
    path: "net.log.emit"
    description:
      zh: >
          emit 的对外入口。
          
      en: >
          Public entry emit of Use-case Logging.
          
---
