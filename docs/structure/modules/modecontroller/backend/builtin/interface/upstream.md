---
uid: 3f804d1f
id: modecontroller.backend.builtin.interface.upstream
parent: modecontroller.backend.builtin.interface
tags: [builtin]
name: {zh: "上游清单查询", en: "Upstream Queries"}
description:
  zh: >
      release / 资产 / 下载地址 / digest；Streamline 只认 x64 那份。
      
  en: >
      release / 资产 / 下载地址 / digest；Streamline 只认 x64 那份。
      
revision: 4994d582f89cd6f78cd2a8894dbd5317bc4ab8b8
updated_at: "2026-12-12T01:17:33.618Z"
fingerprint: efdc04b9e8d22d1ecaa328eea16eea770772f2505d5cf1f4a623f81be3c0a4d2
source:
  - path: "endfieldmodcontroller/builtin/upstream.py"
apis:
  - protocol: rpc
    path: "builtin.upstream.latest_release_asset"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.builtin.interface.constants
    label: {zh: "调用", en: "Calls"}
---
