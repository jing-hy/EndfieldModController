---
uid: 9157b435
id: modecontroller.backend.activation.staging.probe
parent: modecontroller.backend.activation.staging
tags: [activation]
name: {zh: "加载探针", en: "Load Probe"}
description:
  zh: >
      写加载探针：确认我们生成的 ini 有没有被加载、[Present] 有没有跑。
      
  en: >
      写加载探针：确认我们生成的 ini 有没有被加载、[Present] 有没有跑。
      
revision: 5f7f5be9a4deb55d1e5d8899ae349350d9553b12
updated_at: "2026-12-11T18:17:41.313Z"
fingerprint: 3bc0d24285fcb200d0aa4ec8cb21c0d6a1373ae5e5be824ee9a22c1034ece5a4
source:
  - path: "endfieldmodcontroller/staging/probe.py"
apis:
  - protocol: rpc
    path: "staging.probe.write"
    description:
      zh: >
          对外入口（详见模块正文）
          
      en: >
          Public entry (see module body)
          
deps:
  - kind: call
    to: modecontroller.backend.activation.staging.files
    label: {zh: "调用", en: "Calls"}
---
