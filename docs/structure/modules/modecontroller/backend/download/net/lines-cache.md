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
      
revision: c8070fcd34ad82a914cda01e2401d5c3e7d47036
updated_at: "2026-12-06T14:01:51.228Z"
fingerprint: 2876c1c371dcb8f920c40bc8fcaaefdef087f13de03eca50ed110553e26f2a28
source:
  - path: "endfieldmodcontroller/net/lines_cache.py"
    line: 1
    end_line: 92
apis: []
deps:
  - kind: call
    to: modecontroller.backend.download.net.constants
    label: {zh: "缓存路径与冷却", en: "Path and cooldowns"}
---
