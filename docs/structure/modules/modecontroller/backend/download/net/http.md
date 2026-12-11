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
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.326Z"
fingerprint: e6868f31c22e0c55754272dc0a3dbe0a99b6975f5b9e29e5611e38bc946fcda5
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
