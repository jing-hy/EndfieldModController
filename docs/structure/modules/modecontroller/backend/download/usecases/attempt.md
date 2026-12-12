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
      
revision: bcde8d899b27721bc212fd0cd9cdfa96d9c8b586
updated_at: "2026-12-12T12:57:25.870Z"
fingerprint: 49aa6c7f30c75c4621c7f1249159c2bb571ed07091a6cb0b78d0da428a7d295a
source:
  - path: "endfieldmodcontroller/usecases/net/attempt.py"
    line: 1
    end_line: 367
apis:
  - protocol: rpc
    path: "net.attempt.attempt_line"
    description:
      zh: >
          在**一条**线路上完成下载；慢/抖时临时上并发。不负责计时汇总与日志收尾。
          
      en: >
          Public entry attempt_line of Single-line Attempt.
          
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
