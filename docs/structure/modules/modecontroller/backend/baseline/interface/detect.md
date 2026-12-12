---
uid: b7ccee47
id: modecontroller.backend.baseline.interface.detect
parent: modecontroller.backend.baseline.interface
tags: [baseline]
name: {zh: "目录与代理探测", en: "Directory & Proxy Detection"}
description:
  zh: >
      游戏目录定位、loader/OptiScaler 标记、随包 proxy 哈希白名单与随包 dll 名。
      
  en: >
      游戏目录定位、loader/OptiScaler 标记、随包 proxy 哈希白名单与随包 dll 名。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.491Z"
fingerprint: 9377917267d0b335e3323e24796b1d56ab455048fb13f152689527e145e5d3f5
source:
  - path: "endfieldmodcontroller/baseline/detect.py"
apis:
  - protocol: rpc
    path: "baseline.detect.game_dir"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.detect.bundled_proxy_hashes"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.interface.constants
    label: {zh: "调用", en: "Calls"}
  - kind: call
    to: modecontroller.backend.baseline.interface.files
    label: {zh: "调用", en: "Calls"}
---
