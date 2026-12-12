---
uid: a567f70a
id: modecontroller.backend.baseline.interface.upstream
parent: modecontroller.backend.baseline.interface
tags: [baseline]
name: {zh: "官方接口访问", en: "Upstream Access"}
description:
  zh: >
      官方最新版本、单文件地址、HEAD 比大小、按址下载；urllib 只在这里，且显式不走系统代理。
      
  en: >
      官方最新版本、单文件地址、HEAD 比大小、按址下载；urllib 只在这里，且显式不走系统代理。
      
revision: c85504272f8b99a06fe5bfa2d6aa23d63a787685
updated_at: "2026-12-12T06:55:59.492Z"
fingerprint: 22f638f2d5b26d297ce26fa5912debfb78c1ad03a65e6518b63c0ecfd30bee66
source:
  - path: "endfieldmodcontroller/baseline/upstream.py"
apis:
  - protocol: rpc
    path: "baseline.upstream.fetch_latest"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
  - protocol: rpc
    path: "baseline.upstream.probe"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.baseline.interface.constants
    label: {zh: "调用", en: "Calls"}
---
