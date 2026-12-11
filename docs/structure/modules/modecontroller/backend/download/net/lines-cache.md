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
      
revision: 4ce986fcd2689694a0f73f0015ccea681c940674
updated_at: "2026-12-11T18:26:43.341Z"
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
