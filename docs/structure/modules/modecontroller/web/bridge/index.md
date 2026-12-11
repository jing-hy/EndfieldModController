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
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.448Z"
fingerprint: c469de812142030bb490e69fb1c7fb48ed2490dcb5449c4ca2ec60fae0ab1f84
source:
  - path: "frontend/src/lib/bridge.js"
---

桥接层的容器：端口由前端领域声明，真实实现走 pywebview，模拟实现走夹具；组合根按编译期常量选一个。

2026-12-11 从「单个 bridge.js」晋升为容器：一个文件一个节点（端口 / 真实 / 模拟 / 夹具 / 组合根 / 类型）。
