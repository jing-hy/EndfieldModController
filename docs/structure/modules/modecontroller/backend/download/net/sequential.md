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
      
revision: 1a07039d2b9024de035f7a983b8748822d5fcc8b
updated_at: "2026-12-18T15:07:25.716Z"
fingerprint: 04ec96156069079142969a4cad31d1a196de1659caeea886d4f6d531644f9f64
source:
  - path: "endfieldmodcontroller/net/sequential.py"
    line: 1
    end_line: 135
apis:
  - protocol: file
    path: "sequential"
    description:
      zh: >
          纯数据/配置：单连接下载；没有可调用入口，值直接从这里取。
          
      en: >
          Pure data or configuration (Sequential Download); nothing callable, values are read directly.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.http
    label: {zh: "读连接", en: "Reads via HTTP"}
  - kind: call
    to: modecontroller.backend.download.net.pacing
    label: {zh: "窗口与读块", en: "Window and chunking"}
---
