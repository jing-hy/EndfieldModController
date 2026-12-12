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
      
revision: 30434e13256548925679847c28d87f46528950b6
updated_at: "2026-12-12T11:13:32.663Z"
fingerprint: 82ebe22c9bf67b62c8454be488782999f71925494cec970b4a5c156fc996d146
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
