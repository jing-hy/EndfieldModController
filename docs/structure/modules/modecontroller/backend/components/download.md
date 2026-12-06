---
uid: b1d11002
id: modecontroller.backend.components.download
parent: modecontroller.backend.components
tags: [download]
name: {zh: "下载与解压", en: "Fetch & Extract"}
description:
  zh: >
      把压缩包拿回来：带重试与降级回退的 HTTP、稳定下载缓存（慢网用户不会为了同一份文件重下一次）、GameBanana 最新文件查询，以及按机器情况用 7-Zip 或系统自带 bsdtar 解压。
      
  en: >
      Fetch archives: HTTP with retry and legacy fallback, a stable download cache so a slow connection never re-downloads the same file, GameBanana's latest-file lookup, and extraction via 7-Zip or the bundled Windows bsdtar depending on what the machine has.
      
revision: 12ec177fe78279cdd8c6e3c25f65e8a926c10714
updated_at: "2026-12-06T05:26:52.957Z"
fingerprint: 3cb54df6d0131c1afa6c55e062999ee16c1aa39b35e3e404862b89c3675b531b
source:
  - path: "endfieldmodcontroller/dependencies.py"
    line: 226
    end_line: 276
  - path: "endfieldmodcontroller/dependencies.py"
    line: 433
    end_line: 445
  - path: "endfieldmodcontroller/dependencies.py"
    line: 491
    end_line: 524
apis:
  - protocol: rpc
    path: "_download"
    description:
      zh: >
          带重试、降级回退与**稳定下载缓存**的 HTTP 获取（慢网用户不会为同一份文件重下）。
          
      en: >
          HTTP fetch with retry, legacy fallback and a stable download cache (a slow line never re-downloads the same file).
          
  - protocol: rpc
    path: "extract_archive"
    description:
      zh: >
          用这台机器有的工具（7-Zip 或 Windows bsdtar）解压 zip / 7z / rar。
          
      en: >
          Extract zip / 7z / rar using whichever tool this machine has (7-Zip or Windows bsdtar).
          
  - protocol: rpc
    path: "find_archive_tool"
    description:
      zh: >
          按优先级找出可用的解压工具。
          
      en: >
          Which archive tool is available, in priority order.
          
deps:
  - kind: call
    to: modecontroller.backend.components.manifest
    label: {zh: "读清单", en: "Reads the manifest"}
  - kind: call
    to: modecontroller.backend.components.fastnet
    label: {zh: "调用其函数", en: "Calls its functions"}
---
