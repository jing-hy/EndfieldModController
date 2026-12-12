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
      
revision: 4b9b8fb5d6ce18dde4696d9d0e2393070112dae0
updated_at: "2026-12-12T06:22:09.509Z"
fingerprint: a3e91243da1409195ec3e58a16dc015ed6d24cde67744dc910625e414b797e18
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
