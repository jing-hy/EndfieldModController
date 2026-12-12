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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.729Z"
fingerprint: 70ef6e727f76ed56726d5a5ce3ff13bc316aa6c1967b9f743691e6eb6951dd18
source:
  - path: "endfieldmodcontroller/net/lines_cache.py"
    line: 1
    end_line: 92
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
