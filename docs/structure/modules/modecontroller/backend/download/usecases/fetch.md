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
      
revision: f98f9f0b527bf46e11a3fbf55c975ee608e557e5
updated_at: "2026-12-11T16:20:35.708Z"
fingerprint: 45fae3681180bc3e8ca0556450649fcb36436d7dfa61180f986d480b36e367e0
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
