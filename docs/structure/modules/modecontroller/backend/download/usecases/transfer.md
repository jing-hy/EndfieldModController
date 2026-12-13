---
uid: c01a0007
id: modecontroller.backend.download.usecases.transfer
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "多线路下载", en: "Multi-line Transfer"}
description:
  zh: >
      统管一次下载：同一个目标文件串行化，轮着试哪条线路，失败按证书/限流/域名解析三种账分开记，慢直连最后还能回直连单连接兜底。
      
  en: >
      Runs one download end to end: serialises the same target file, walks the line order, books failures per kind (cert / rate limit / DNS), and falls back to a single direct connection at the end.
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.941Z"
fingerprint: 88e0426940374acd262e78a2d17cc276e52cfd4fc74818bf20fe4d26470a8e36
source:
  - path: "endfieldmodcontroller/usecases/net/transfer.py"
    line: 1
    end_line: 242
apis:
  - protocol: rpc
    path: "net.transfer.download"
    description:
      zh: >
          下载一个文件（完整说明见 `_download_impl`）。
          
      en: >
          Public entry download of Multi-line Transfer.
          
  - protocol: rpc
    path: "net.transfer.download_file"
    description:
      zh: >
          下载一个文件；慢/抖时**临时**启用并发分块，直连不通时**临时**换镜像线路。
          
      en: >
          Public entry download_file of Multi-line Transfer.
          
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.attempt
    label: {zh: "逐条线路尝试", en: "Per-line attempt"}
  - kind: call
    to: modecontroller.backend.download.usecases.lines
    label: {zh: "线路顺序", en: "Line order"}
  - kind: call
    to: modecontroller.backend.download.usecases.gate
    label: {zh: "识别限流", en: "Rate-limit check"}
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "DNS 冷却/状态", en: "Cooldown and state"}
---
