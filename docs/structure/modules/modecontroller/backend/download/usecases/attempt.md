---
uid: c01a0006
id: modecontroller.backend.download.usecases.attempt
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "单线路下载", en: "Single-line Attempt"}
description:
  zh: >
      在一条线路上从上到下走完：先探多快、判这包可不可信、已存在就跳过、按实测决定续传/单连接/试用并发，最后统一校验落位。所有成功路径都过同一道收尾。
      
  en: >
      One line from head to tail: probe speed, trust the payload, skip if already complete, choose resume/single/trial-boost, then one shared verify-and-place step.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.327Z"
fingerprint: ee1b44e6e32ed3a20c3fc30eafd06d4c590ec9abb36121323e036244de00430e
source:
  - path: "endfieldmodcontroller/usecases/net/attempt.py"
    line: 1
    end_line: 367
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.gate
    label: {zh: "并发门禁", en: "Boost gate"}
  - kind: call
    to: modecontroller.backend.download.usecases.payload
    label: {zh: "假包判死", en: "Payload guard"}
  - kind: call
    to: modecontroller.backend.download.usecases.settle
    label: {zh: "收尾记账", en: "Settle report"}
  - kind: call
    to: modecontroller.backend.download.usecases.ports
    label: {zh: "经端口动手", en: "Via ports"}
---
