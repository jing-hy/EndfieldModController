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
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.613Z"
fingerprint: 578b1f95143a2cee06cd722f01b15da3dfeedd322dac4a26ed667478b53f4790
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
