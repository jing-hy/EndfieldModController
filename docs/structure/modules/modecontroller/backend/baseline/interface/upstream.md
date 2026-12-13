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
      
revision: 4aff21d6cf4ec60ff429de90c17d9958bcb08c74
updated_at: "2026-12-13T13:51:35.913Z"
fingerprint: 2b40361cfd863a0c72d134cc1d0c1a9f0e23faf967da608409ea09fecf409c90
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
