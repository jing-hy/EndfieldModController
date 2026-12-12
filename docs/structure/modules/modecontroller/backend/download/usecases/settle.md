---
uid: c01a0009
id: modecontroller.backend.download.usecases.settle
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "收尾记账", en: "Settle"}
description:
  zh: >
      把速度与耗时填进报告并存成上一次结果，界面据此画速度卡。不判断成败。
      
  en: >
      Fills speed and elapsed time into the report and stores it as the last result for the UI speed card. No pass/fail judgement.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.735Z"
fingerprint: a68acd615e9993d40b9a048cc7290087d4ccd5069d636e9d96575f5a3935b515
source:
  - path: "endfieldmodcontroller/usecases/net/settle.py"
    line: 1
    end_line: 29
apis:
  - protocol: file
    path: "settle"
    description:
      zh: >
          纯数据/配置：收尾记账；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Settle); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "写上次结果", en: "Stores last result"}
  - kind: call
    to: modecontroller.backend.download.usecases.ports
    label: {zh: "算速度", en: "Speed math"}
---
