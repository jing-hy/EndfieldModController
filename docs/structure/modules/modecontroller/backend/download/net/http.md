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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.729Z"
fingerprint: bcb917ffdad7b41a65f2794203916f35db63d0ca255d6ac845afaba95a288343
source:
  - path: "endfieldmodcontroller/net/http.py"
    line: 1
    end_line: 216
apis:
  - protocol: rpc
    path: "net.http.probe"
    description:
      zh: >
          返回 (总大小, 是否支持 Range, 最终 URL, 首字节, Content-Type)。
          
      en: >
          Public entry probe of HTTP and Probing.
          
  - protocol: rpc
    path: "net.http.read_body"
    description:
      zh: >
          读完整正文（HTML / JSON 这类小请求），返回 `(最终 URL, 内容)`。
          
      en: >
          Public entry read_body of HTTP and Probing.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "常量与异常", en: "Constants and errors"}
  - kind: call
    to: modecontroller.backend.download.net.env
    label: {zh: "代理", en: "Proxy"}
---
