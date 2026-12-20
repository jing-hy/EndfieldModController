---
uid: c02a0009
id: modecontroller.backend.download.net.lines-cache
parent: modecontroller.backend.download.net
tags: [download]
name: {zh: "线路成绩", en: "Line Cache"}
description:
  zh: >
      把哪条快、哪条被封记进一个小 JSON：再次下载时先试快的，失败的按原因各自冷却。
      
  en: >
      Remembers which line was fast and which was blocked in a small JSON so the next download tries the fast ones first and respects per-failure cooldowns.
      
revision: 2ab659ec9162eb619510e7528472f9127cf45dbe
updated_at: "2026-12-20T12:57:30.624Z"
fingerprint: f5d27e742bd4ab80e5933d3810dffd029d8ebb6312dc17fa43330e2aaca270fc
source:
  - path: "endfieldmodcontroller/net/lines_cache.py"
    line: 1
    end_line: 123
apis:
  - protocol: rpc
    path: "net.lines_cache.clear_line_cache"
    description:
      zh: >
          clear_line_cache 的对外入口。
          
      en: >
          Public entry clear_line_cache of Line Cache.
          
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "缓存路径与冷却", en: "Path and cooldowns"}
---
