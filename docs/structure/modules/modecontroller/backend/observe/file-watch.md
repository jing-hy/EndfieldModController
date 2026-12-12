---
uid: b1d0f00c
id: modecontroller.backend.observe.file-watch
parent: modecontroller.backend.observe
tags: [watchdog]
name: {zh: "关键文件守护", en: "Key-File Watchdog"}
description:
  zh: >
      盯住程序依赖的关键文件：如果某一个老是被删（杀毒、别的工具），要发现、要记住哪些已经被确认过，并给出“把某个文件夹加白名单”的建议，而不是等到后面默默失败。
      
  en: >
      Keep an eye on the files the program depends on: if one keeps disappearing (antivirus, another tool), notice it, remember which ones were already acknowledged, and surface a suggestion to whitelist the folder instead of failing silently later.
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.673Z"
fingerprint: d54751eb21131ffeb2537bb15bddf0996717078eddf0e1d5eb758a2803417d21
source:
  - path: "endfieldmodcontroller/filewatch.py"
    line: 430
    end_line: 480
  - path: "endfieldmodcontroller/filewatch.py"
    line: 483
    end_line: 488
  - path: "endfieldmodcontroller/filewatch.py"
    line: 491
    end_line: 505
apis:
  - protocol: rpc
    path: "filewatch.scan"
    description:
      zh: >
          采样关键文件，发现哪些老是被删。
          
      en: >
          Sample the key files and notice which ones keep disappearing.
          
  - protocol: rpc
    path: "filewatch.pending"
    description:
      zh: >
          值得告诉用户的条目（在**一键启动**时问，不是开管理器时）。
          
      en: >
          Entries worth telling the user about (asked at one-click launch, not at app start).
          
  - protocol: rpc
    path: "filewatch.ack"
    description:
      zh: >
          标记为已知晓，同一条提醒不再重复弹。
          
      en: >
          Mark them as acknowledged so the same warning does not nag again.
          
---
