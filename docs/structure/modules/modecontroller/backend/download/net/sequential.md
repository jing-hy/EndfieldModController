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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.327Z"
fingerprint: 321c6fff72bbc5b242d3a065806799811af1df375a2aae21110e185bfa9a6d8c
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
