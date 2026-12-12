---
uid: c02a0006
id: modecontroller.backend.download.net.sequential
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "单连接下载", en: "Sequential Download"}
description:
  zh: >
      从头或断点起顺序读，边读边报进度，每秒检查一次暂停；拿不到数据超过窗口就判定这条线路不通。
      
  en: >
      Sequential read from offset, streaming progress, per-second cancellation checks, and declaring the line dead when nothing arrives within the window.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.508Z"
fingerprint: f4285040fa4376e60a9b38b4d786e2cb0d78150c8a1dac63a51c5510ee9bab24
source:
  - path: "endfieldmodcontroller/net/sequential.py"
    line: 1
    end_line: 135
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.http
    label: {zh: "读连接", en: "Reads via HTTP"}
  - kind: call
    to: modecontroller.backend.download.net.pacing
    label: {zh: "窗口与读块", en: "Window and chunking"}
---
