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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.498Z"
fingerprint: c792f7aacd887717c0381a5c73ec333f3d003bf75482649059334d26756da517
source:
  - path: "endfieldmodcontroller/usecases/net/transfer.py"
    line: 1
    end_line: 242
apis: []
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
