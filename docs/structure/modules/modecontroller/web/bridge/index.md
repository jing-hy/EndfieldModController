---
uid: b2c0b001
id: modecontroller.web.bridge
parent: modecontroller.web
tags: [bridge, frontend]
name: {zh: "后端桥接", en: "Backend Bridge"}
description:
  zh: >
      前端与后端的唯一通道：领域声明端口（ready/waitReady/invoke/reportError），真实实现走 pywebview、模拟实现走夹具，组合根按编译期常量选一个；页面不许裸调 window.pywebview。
      
  en: >
      The only frontend-to-backend channel: domain-declared port, pywebview implementation, mock implementation, chosen by the composition root.
      
revision: f130f4a7dab2cc937758100308c5abe34cf371f5
updated_at: "2026-12-11T14:57:46.404Z"
fingerprint: 1604f25df76aaa38d44d8f4ed53b79e6ac4bfb6448e3c20465b9c32b5fd247a1
source:
  - path: "frontend/src/lib/bridge.js"
---

桥接层的容器：端口由前端领域声明，真实实现走 pywebview，模拟实现走夹具；组合根按编译期常量选一个。

2026-12-11 从「单个 bridge.js」晋升为容器：一个文件一个节点（端口 / 真实 / 模拟 / 夹具 / 组合根 / 类型）。
