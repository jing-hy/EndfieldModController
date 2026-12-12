---
uid: c02a0004
id: modecontroller.backend.download.net.http
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "连接与探测", en: "HTTP and Probing"}
description:
  zh: >
      开连接（含代理）、探测大小与是否支持 Range 并顺手带回首字节、TCP 预检、多线路单字节体检、可读性轮询、读完整正文。
      
  en: >
      Opens connections through the proxy, probes size/Range plus the first bytes, checks TCP reachability, health-checks several lines, polls readability and reads a whole body.
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.526Z"
fingerprint: a70ccba460ece54280a3eeb9275f709cca6c48617691eb3746b979be535032c9
source:
  - path: "endfieldmodcontroller/net/http.py"
    line: 1
    end_line: 216
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "常量与异常", en: "Constants and errors"}
  - kind: call
    to: modecontroller.backend.download.net.env
    label: {zh: "代理", en: "Proxy"}
---
