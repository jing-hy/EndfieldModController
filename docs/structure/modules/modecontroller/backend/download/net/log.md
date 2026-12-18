---
uid: c02a0012
id: modecontroller.backend.download.net.log
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "接口层日志出口", en: "Interface Logging"}
description:
  zh: >
      一行转发：有回调就写，没有就静默。
      
  en: >
      One-line forwarder: writes through the callback when present.
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.713Z"
fingerprint: eff8d0dc493446bf12c8b0edfc12a12f5a86ff7ab1354dbe4a50c0a41e27aaca
source:
  - path: "endfieldmodcontroller/net/log.py"
    line: 1
    end_line: 12
apis:
  - protocol: file
    path: "log"
    description:
      zh: >
          纯数据/配置：接口层日志出口；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Interface Logging); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "日志类型", en: "Log type"}
---
