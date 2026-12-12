---
uid: c01a0005
id: modecontroller.backend.download.usecases.lines
parent: modecontroller.backend.download.usecases
tags: [download]
name: {zh: "线路选择", en: "Line Ordering"}
description:
  zh: >
      这次先试谁、谁先跳过：失败的按各自冷却期让位，直连实测比镜像慢就让位，用户手选的镜像排到最前但别的不删。
      
  en: >
      Which line to try first and which to skip: cooldown per failure kind, direct yields when measured slower than mirrors, a hand-picked mirror goes first without dropping fallbacks.
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.733Z"
fingerprint: 7a862c6393099f85bf9cc4ef5add18a25da757d45beb9ae6578cee219ac38055
source:
  - path: "endfieldmodcontroller/usecases/net/lines.py"
    line: 1
    end_line: 192
apis:
  - protocol: rpc
    path: "net.lines.mirror_table"
    description:
      zh: >
          界面用：内置镜像表 + 每条的实测情况（速度/是否被封锁）。
          
      en: >
          Public entry mirror_table of Line Ordering.
          
  - protocol: rpc
    path: "net.lines.line_status"
    description:
      zh: >
          line_status 的对外入口。
          
      en: >
          Public entry line_status of Line Ordering.
          
  - protocol: rpc
    path: "net.lines.resolve_lines"
    description:
      zh: >
          按策略给出尝试顺序（只在需要时才有镜像）。
          
      en: >
          Public entry resolve_lines of Line Ordering.
          
deps:
  - kind: call
    to: modecontroller.backend.download.usecases.state
    label: {zh: "读策略与冷却", en: "Reads policy and cooldowns"}
  - kind: call
    to: modecontroller.backend.download.net.urls
    label: {zh: "能否套镜像", en: "Mirrorable check"}
  - kind: call
    to: modecontroller.backend.download.usecases.ports
    label: {zh: "读线路成绩", en: "Reads line cache"}
---
