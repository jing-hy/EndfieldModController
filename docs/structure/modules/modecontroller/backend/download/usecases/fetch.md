---
uid: c01a0008
id: modecontroller.backend.download.usecases.fetch
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "网页抓取", en: "Small Fetch"}
description:
  zh: >
      读一小段网页或 JSON（公告、版本号这类）：直连不通自动换镜像，读取期间每秒检查一次用户有没有点暂停，站点用错误码带正文时也别丢正文。
      
  en: >
      Reads a small page or JSON blob: line fallback when direct is dead, cancellable every second, and keeps the body even when the site answers with an error status.
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.508Z"
fingerprint: 14215d10eb5fea861ebd9102fd601d37e36bbaa4bf3b401aff2d66e7c69ad929
source:
  - path: "endfieldmodcontroller/usecases/net/fetch.py"
    line: 1
    end_line: 67
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.lines
    label: {zh: "线路顺序", en: "Line order"}
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "线路模式", en: "Line mode"}
---
