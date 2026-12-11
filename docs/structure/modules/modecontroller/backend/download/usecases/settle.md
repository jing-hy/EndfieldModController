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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.344Z"
fingerprint: c99f953ec1fa453d6e27e9cb740722d89a0dc6bd9a7b2f2052393b503ef1fa8f
source:
  - path: "endfieldmodcontroller/usecases/net/settle.py"
    line: 1
    end_line: 29
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "写上次结果", en: "Stores last result"}
  - kind: call
    to: modecontroller.backend.download.usecases.ports
    label: {zh: "算速度", en: "Speed math"}
---
