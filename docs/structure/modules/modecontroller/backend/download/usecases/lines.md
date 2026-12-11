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
      
revision: 1598ae7d0966c726505adaa1068ae2787ba394f6
updated_at: "2026-12-11T16:07:17.497Z"
fingerprint: cae7558f74c1141f3b8ca165a7b43f9cf5f13e2b60fa4f8160037f854b6b8ece
source:
  - path: "endfieldmodcontroller/usecases/net/lines.py"
    line: 1
    end_line: 192
apis: []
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
