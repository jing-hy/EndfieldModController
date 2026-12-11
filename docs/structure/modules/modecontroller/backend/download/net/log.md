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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.326Z"
fingerprint: eff8d0dc493446bf12c8b0edfc12a12f5a86ff7ab1354dbe4a50c0a41e27aaca
source:
  - path: "endfieldmodcontroller/net/log.py"
    line: 1
    end_line: 12
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "日志类型", en: "Log type"}
---
